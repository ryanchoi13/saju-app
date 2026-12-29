"""Daily fortune projection backed by the complete Myeongri core query."""

from __future__ import annotations

from app.engine.korean import ida, josa
import copy
import logging
from datetime import date

from app.engine.constants import GAN_KO, ZHI_KO
from app.engine.core.models import MyeongriCoreResult
from app.engine.semantic.queries import build_service_query
from app.engine.services.simple_menu import DINNER_CHICKEN, daily_choices
from app.engine.services.daily_menu import BREAKFAST_BAPSANG, BREAKFAST_SIMPLE, BREAKFAST_WIDENED, MENU_POOL, NOT_A_MEAL, _SIMILAR, recommend_daily_menus
from app.engine.services.menu_categories import menu_category
from app.engine.services.daily_guidance import build_daily_guidance
from app.engine.services import menu_state
from app.engine.services import daily_copy, daily_menu_copy, daily_sections, daily_rx, daily_score, daily_shinsal, daily_story, daily_talisman, lucky_items
from app.engine.services.annual_copy import seed_from
from app.engine.services.daily_scenarios import select_daily_scenario
from app.engine.services.daily_topics import select_daily_topics
from app.engine.semantic.overall import select_overall_domains
from app.engine.services.overall_narrative import render_overall
from app.engine.services.element_balance import natal_balance, daily_blend, tongguan_day, luck_card_element
from app.engine.services.lunar_day import lunar_info


DAILY_FORTUNE_VERSION = "daily-fortune-v8-story-v2"
logger = logging.getLogger(__name__)

_TEN_GOD_KO = {
    "peer": "비견",
    "rob_wealth": "겁재",
    "eating_god": "식신",
    "hurting_officer": "상관",
    "direct_wealth": "정재",
    "indirect_wealth": "편재",
    "direct_officer": "정관",
    "seven_killings": "편관",
    "direct_resource": "정인",
    "indirect_resource": "편인",
}

_RELATION_KO = {
    "stem_combination": "천간합",
    "branch_six_combination": "육합",
    "branch_three_combination": "삼합",
    "branch_half_combination": "반합",
    "branch_directional_combination": "방합",
    "stem_control": "천간극",
    "branch_clash": "충",
    "branch_punishment": "형",
    "branch_harm": "해",
    "branch_break": "파",
}
_SUPPORT_RELATIONS = {
    "stem_combination", "branch_six_combination", "branch_three_combination",
    "branch_half_combination", "branch_directional_combination",
}
_TENSION_RELATIONS = {
    "stem_control", "branch_clash", "branch_punishment", "branch_harm", "branch_break",
}

_ELEMENT_GUIDE = {
    "木": {
        "ko": "목",
        "numbers": "3, 8",
        "direction": "동쪽",
        "colors": ["그린", "청록"],
    },
    "火": {
        "ko": "화",
        "numbers": "2, 7",
        "direction": "남쪽",
        "colors": ["레드", "코랄"],
    },
    "土": {
        "ko": "토",
        "numbers": "5, 10",
        "direction": "중앙·생활권 안쪽",
        "colors": ["베이지", "브라운"],
    },
    "金": {
        "ko": "금",
        "numbers": "4, 9",
        "direction": "서쪽",
        "colors": ["화이트", "실버"],
    },
    "水": {
        "ko": "수",
        "numbers": "1, 6",
        "direction": "북쪽",
        "colors": ["네이비", "블랙"],
    },
}

_TALISMAN = {
    "木": ("성장진전부 (成長進展)", "성장과 꾸준한 진전", "wood_growth"),
    "火": ("명광활력부 (明光活力)", "표현과 활력의 보강", "fire_vitality"),
    "土": ("안정수호부 (安定守護)", "안정과 생활 기반의 정돈", "earth_stability"),
    "金": ("결단정리부 (決斷整理)", "판단과 정리의 힘", "metal_clarity"),
    "水": ("지혜유통부 (智慧流通)", "유연한 판단과 흐름", "water_wisdom"),
}

_SHENSHA_KO = {
    "travel_horse": ("역마살", "움직임과 이동을 활용하면 흐름을 살리기 좋아요."),
    "peach_blossom": ("도화살", "사람의 시선이 모이기 쉬우니 만남과 표현을 자연스럽게 활용해 보세요."),
    "flower_canopy": ("화개살", "혼자 집중해 생각을 정리하는 시간이 도움이 돼요."),
    "solitary_star": ("고신살", "혼자 판단을 끝내기보다 필요한 말은 짧게라도 확인하면 오해가 줄어요."),
    "widow_star": ("과숙살", "감정을 안으로만 쌓지 말고 믿을 만한 사람과 나누는 편이 좋아요."),
    "literary_star": ("문창귀인", "읽고 쓰고 정리하는 일에서 도움을 받기 좋아요."),
    "heavenly_noble": ("천을귀인", "막힌 일은 혼자 붙들기보다 적절한 도움을 구해 보세요."),
}


def _daily_relationships(query: dict) -> list[dict]:
    changes = (query.get("activated_state") or {}).get("relationship_changes", [])
    found = []
    seen = set()
    for item in changes:
        members = item.get("members", [])
        if not any(member.get("pillar") == "timing:daily" for member in members):
            continue
        symbols = tuple(sorted(member.get("symbol", "") for member in members))
        key = (item.get("type"), symbols)
        if key in seen:
            continue
        seen.add(key)
        found.append(item)
    return found


def _independent_relation_counts(relations: list[dict]) -> tuple[int, int]:
    """Do not count multiple rules from the same symbols as separate evidence."""

    grouped: dict[tuple, set[str]] = {}
    for item in relations:
        members = tuple(sorted(
            (member.get("pillar"), member.get("position"), member.get("symbol"))
            for member in item.get("members", [])
        ))
        grouped.setdefault(members, set()).add(item.get("type"))
    supportive = 0
    tension = 0
    for types in grouped.values():
        if types & _TENSION_RELATIONS:
            tension += 1
        elif types & _SUPPORT_RELATIONS:
            supportive += 1
    return supportive, tension


# 이야기 톤(보조 메시지·관계 키)은 '체감이 큰' 신호만 쓴다. 천간극·해·파는 매일 거의 걸리는
# 약한 신호라(60일 표본에서 천간극만 하루 2회꼴) 톤 판정에서 빼고, 근거(evidence)에는 그대로 남긴다.
# 운(대운·월운)과의 관계도 톤에서는 뺀다 — '오늘 하루'의 체감은 일진 × 원국이 먼저다.
_STORY_TENSION = {"branch_clash", "branch_punishment"}
_STORY_SUPPORT = {"stem_combination", "branch_six_combination", "branch_three_combination",
                  "branch_half_combination"}


def _story_relation_counts(relations: list[dict]) -> tuple[int, int, set[str]]:
    natal = [r for r in relations
             if all(m.get("pillar") in {"timing:daily", "year", "month", "day", "hour"} for m in r.get("members", []))]
    strong_t = [r for r in natal if r.get("type") in _STORY_TENSION]
    strong_s = [r for r in natal if r.get("type") in _STORY_SUPPORT]
    s, _ = _independent_relation_counts(strong_s)
    _, t = _independent_relation_counts(strong_t)
    return s, t, {r.get("type") for r in strong_t}


def _daily_shensha(core: MyeongriCoreResult) -> list[str]:
    evidence = {item.id: item for item in core.evidence}
    names = []
    for item in core.shensha:
        if item.activation == "observed":
            continue
        matched_today = False
        for evidence_id in item.evidence_ids:
            source = evidence.get(evidence_id)
            timing_matches = source.source_values.get("timing_matches", []) if source else []
            if any(match.get("position") == "daily" for match in timing_matches):
                matched_today = True
                break
        if matched_today:
            names.append(item.name)
    return names


def _primary_operation(query: dict) -> dict:
    operations = query.get("synthesis", {}).get("favorable_operations", [])
    return operations[0] if operations else {"operation": "unconfirmed", "elements": []}


def _lucky_element(query: dict, daily_element: str) -> str:
    favorable = query.get("semantic_state", {}).get("favorable_elements", [])
    return favorable[0] if favorable else daily_element


def _menu_timing_element_weights(timing: dict, semantic: dict | None = None, balance: dict | None = None) -> dict[str, int]:
    """Conservative service translation, not a classical food prescription.

    Presence does not imply dietary need. Timing only modulates directions already
    assessed by the core; uncertain relationships never become transformations here.
    """
    semantic = semantic or {}
    favorable = set(semantic.get("favorable_elements", []))
    caution = set(semantic.get("caution_elements", []))
    exposure: dict[str, int] = {}
    for axis, weight in (("luck_cycle", 1), ("annual", 1), ("monthly", 2), ("daily", 3)):
        pillar = (timing.get(axis) or {}).get("pillar") or {}
        for key in ("stem_element", "branch_element"):
            element = pillar.get(key)
            if element:
                exposure[element] = exposure.get(element, 0) + weight
    cap = 3 if semantic.get("confidence") in {"low", "undetermined", None} else 4
    result = {}
    for element in favorable | caution:
        if element in favorable and element in caution:
            result[element] = 0  # Conflicting core directions: no invented resolution.
        else:
            value = min(cap, 2 + exposure.get(element, 0) // 4)
            result[element] = -value if element in caution else value
    if not result and balance:   # 코어 방향이 보류면 원국 균형 추정으로 상수 층을 채운다
        ranking = balance["ranking"]
        result[ranking[0]] = 3
        result[ranking[1]] = result.get(ranking[1], 0) + 1
        if balance["scores"][ranking[-1]] < 0:
            result[ranking[-1]] = -2
    # 오늘 층(변수). 원국 방향이 비어 있어도(표본 120명 전원 favorable 없음) 일진은 매일 순위를 움직인다.
    # 상징적 연결이며 식이 처방이 아니다.
    # 11/10: 조심할 오행·원국에서 넘치는 오행(위에서 음수로 정해진 것)에는 오늘 층을 더하지 않는다.
    # 예전에는 무조건 +5/+3을 더해, 조심할 火가 들어오는 날 오히려 火 음식이 위로 올라갔다(이 파일 첫 원칙 "있다 ≠ 필요하다" 위배).
    if not semantic and not balance:
        return result            # 원국 정보가 전혀 없으면 오늘 층만으로 방향을 만들지 않는다(운영에서는 balance 가 늘 들어옴)
    daily_pillar = (timing.get("daily") or {}).get("pillar") or {}
    for key, weight in (("stem_element", 5), ("branch_element", 3)):
        element = daily_pillar.get(key)
        if element and result.get(element, 0) >= 0:
            result[element] = result.get(element, 0) + weight
    return result


_DAY_SEASON_TAGS = {  # 일지의 계절감 → 조후 태그(차고 더움의 상징적 보정)
    "巳": {"cool", "fresh"}, "午": {"cool", "fresh"}, "未": {"cool", "light"},
    "亥": {"warm"}, "子": {"warm"}, "丑": {"warm"},
    "寅": {"fresh"}, "卯": {"fresh"}, "辰": {"light"},
    "申": {"moisten"}, "酉": {"moisten"}, "戌": {"moisten"},
}


def _day_ganji(target: date) -> str:
    """60갑자 일진(달력 계산). 2026-10-05 = 壬子 기준."""
    from app.engine.constants import GAN_KO as _G, ZHI_KO as _Z
    stems, branches = list(_G), list(_Z)
    idx = (48 + (target - date(2026, 10, 5)).days) % 60
    return stems[idx % 10] + branches[idx % 12]


def _menu_climate_tags(query: dict) -> frozenset[str]:
    climate = query.get("diagnostics", {}).get("climate", {})
    if climate.get("status") == "insufficient":
        return frozenset()
    mapping = {"warming": "warm", "cooling": "cool", "moistening": "moisten", "stabilizing": "stabilize"}
    return frozenset(mapping[item["operation"]] for item in climate.get("recommended_operations", [])
                     if item.get("operation") in mapping)


def _score(core: MyeongriCoreResult, day_pillar: str, target_date: date) -> dict:
    """길흉 등급(daily_score). 일진 × 원국 산식 v2.1 → 모집단 분위 → 50~100 표시 점수와 5단계.
    코어 confidence 로 편차를 누르지 않는다 — 용신 보류는 억부 항목이 0 으로 표현한다."""
    return daily_score.evaluate(core, day_pillar, target_date)


_GRADE_STYLE = {   # 11/8 달하 팔레트(먹·종이·인주). 좋음 쪽은 인주 도장, 주의 쪽은 먹 테두리.
    "나쁨": "background:#FDFCF9; color:#1D2129; border:1px solid #1D2129;",
    "주의": "background:#FDFCF9; color:#1D2129; border:1px solid #1D2129;",
    "보통": "background:#F1EEE7; color:#1D2129; border:1px solid #D9D5CB;",
    "좋음": "background:#B5341F; color:#FDFCF9; border:1px solid #B5341F;",
    "아주 좋음": "background:#B5341F; color:#FDFCF9; border:1px solid #B5341F;",
}


def _story_v2(fallback: dict, core: MyeongriCoreResult, evaluation: dict, rx: dict, account_key: str, target_date: date) -> dict:
    """오늘의 이야기 v2(daily_story 은행). daily_rx.render_day 가 30일 이력과 함께 조립해 둔 것을 쓰고, 없으면 여기서 직접 조립한다.
    조립이 실패하면(로그 남김) 예전 이야기(compose_story + enrich_story)를 그대로 돌려준다."""
    try:
        story = rx.get("story")
        if story is None and "story" not in rx:
            story = daily_story.build_story(core, evaluation, rx, account_key, target_date, core.input.gender)
        if not story:
            return fallback
        return daily_story.story_payload(fallback, story)
    except Exception:                                   # noqa: BLE001 — 이야기 실패가 오늘의 운세 전체를 막지 않게
        logger.exception("오늘의 이야기 v2 조립 실패 %s %s", account_key, target_date)
        return fallback


def _badge_style(grade: str) -> str:
    return _GRADE_STYLE.get(grade, _GRADE_STYLE["보통"])


def _menu_curation(core, target_date, current_hour, account_key, lucky_element, operation_name,
                   ganji_han, timing_element_weights, query, recent_menus, seed) -> list[dict]:
    """아침·점심·저녁 카드, 끼니마다 두 개. 하루에 한 번 정해져 몇 시에 보든 같다(현재 시각은 쓰지 않는다)."""
    # 하루 고정이라 같은 사람·같은 날은 다시 계산하지 않는다(지난 4일 재계산이 메뉴 계산의 대부분).
    cache_key = (account_key, repr(core.input), target_date.isoformat(), tuple(sorted(recent_menus)))
    if cache_key in _MENU_CACHE:
        return copy.deepcopy(_MENU_CACHE[cache_key])
    cards = _menu_curation_uncached(core, target_date, account_key, lucky_element, operation_name,
                                    ganji_han, timing_element_weights, query, recent_menus, seed)
    if len(_MENU_CACHE) >= 4096:
        _MENU_CACHE.clear()
    _MENU_CACHE[cache_key] = copy.deepcopy(cards)
    return cards


_MENU_CACHE: dict[tuple, list[dict]] = {}


def _menu_curation_uncached(core, target_date, account_key, lucky_element, operation_name,
                            ganji_han, timing_element_weights, query, recent_menus, seed) -> list[dict]:
    from datetime import timedelta
    from app.engine.constants import GAN_WUXING, ZHI_WUXING
    base_tags = _menu_climate_tags(query)
    natal_weights = dict(timing_element_weights)
    today_pillar = (query["timing"].get("daily") or {}).get("pillar") or {}
    for key, weight in (("stem_element", 5), ("branch_element", 3)):   # 오늘 층을 빼 원국 층만 남긴다
        if today_pillar.get(key):
            natal_weights[today_pillar[key]] = natal_weights.get(today_pillar[key], 0) - weight

    def weights_for(ganji: str) -> dict[str, int]:
        w = dict(natal_weights)
        for element, weight in ((_wx(GAN_WUXING[ganji[0]]), 5), (_wx(ZHI_WUXING[ganji[1]]), 3)):
            w[element] = w.get(element, 0) + weight
        return w

    balance = natal_balance(core)
    favorable = query["semantic_state"].get("favorable_elements", [])

    def lucky_for(ganji: str) -> str:
        # 그날의 보완 오행(build_daily_fortune 과 같은 규칙). 지난날을 다시 계산할 때 오늘 값을 쓰면
        # 그날 시드가 달라져, 실제로 보였던 메뉴와 어긋나고 중복 방지가 샌다.
        if favorable:
            return favorable[0]
        tongguan = tongguan_day(core, ganji[1])
        if tongguan:
            return tongguan["element"]
        return daily_blend(balance, _wx(GAN_WUXING[ganji[0]]), ganji[1])["element"]

    states: dict[date, str | None] = {}

    def state_for(day: date, ganji: str) -> str | None:
        # 12/22 메뉴 '그날 상태'(menu_state). 판정이 실패해도 메뉴는 지금처럼 나온다.
        if day not in states:
            try:
                states[day] = menu_state.decide(core, ganji, day, base_tags)
            except Exception:   # noqa: BLE001
                logger.exception("메뉴 상태 판정 실패 %s", day)
                states[day] = None
        return states[day]

    def pick(meal: str, hour: int, day: date, avoid: frozenset[str], used: frozenset[str]) -> list[str]:
        if meal == "breakfast":
            # 11/10 정오님: 아침은 밥상형 하나 + 간단식형 하나
            first = pick_one(meal, hour, day, avoid, used, 1, BREAKFAST_SIMPLE)       # 간단식을 빼고 고름 = 밥상형
            kind = (lambda n: _SIMILAR.get(menu_category(n), menu_category(n)))
            same_kind = frozenset(m.name for m in MENU_POOL if first and kind(m.name) == kind(first[0]))
            second = pick_one(meal, hour, day, avoid, used | frozenset(first), 1,
                              BREAKFAST_BAPSANG | BREAKFAST_WIDENED | same_kind)   # 간단식형(원래 아침 메뉴, 다른 종류)
            both = first + second
            return both if len(both) == 2 else pick_one(meal, hour, day, avoid, used, 2, frozenset())
        return pick_one(meal, hour, day, avoid, used, 2, frozenset())

    def pick_one(meal: str, hour: int, day: date, avoid: frozenset[str], used: frozenset[str],
                 count: int, extra_excluded: frozenset[str]) -> list[str]:
        ganji = ganji_han if day == target_date else _day_ganji(day)
        state = state_for(day, ganji)
        return recommend_daily_menus(
            target_date=day, current_hour=hour, count=count,
            day_master=account_key or core.input.birth_date.isoformat(),
            daily_ganji=ganji, lucky_element=lucky_element if day == target_date else lucky_for(ganji),
            primary_operation=operation_name,
            recent_menus=recent_menus, timing_element_weights=weights_for(ganji),
            climate_tags=base_tags | frozenset(_DAY_SEASON_TAGS.get(ganji[1], ())),
            blocked_menus=avoid,                  # 그제·어제 같은 끼니에 나온 메뉴는 뺀다
            used_menus=used,                      # 같은 날 앞 끼니에 나온 메뉴도 뺀다
            excluded_menus=_MEAL_EXCLUDED[meal] | extra_excluded,   # 점심엔 저녁 전용, 저녁엔 점심 전용을 뺀다
            menu_state=state, apply_menu_state=True,
        )["menus"]

    def meals_for(day: date, before: dict[str, frozenset[str]]) -> dict[str, list[str]]:
        picked: dict[str, list[str]] = {}
        used: frozenset[str] = frozenset()
        for meal, _, hour in daily_menu_copy.MEALS:
            picked[meal] = pick(meal, hour, day, before.get(meal, frozenset()), used)
            used |= frozenset(picked[meal])
        _prefer_breakfast_native(picked, before)
        _move_chicken_to_dinner(picked, before, day)
        return picked

    def _move_chicken_to_dinner(picked: dict[str, list[str]], before: dict[str, frozenset[str]], day: date) -> None:
        """12/29 정오님: 치킨이 점심에 나오면 같은 날 저녁 메뉴와 서로 바꾼다.
        (예: 점심 양념치킨 + 저녁 알리오 올리오 → 점심 알리오 올리오, 저녁 양념치킨)
        바꿀 만한 저녁 메뉴가 없으면 점심 그 자리만 다시 고른다."""
        lunch, dinner = picked["lunch"], picked["dinner"]
        i = next((n for n, name in enumerate(lunch) if name in DINNER_CHICKEN), None)
        if i is None:
            return
        kind = (lambda n: _SIMILAR.get(menu_category(n), menu_category(n)))
        chicken = lunch[i]
        lunch_kinds = {kind(x) for n, x in enumerate(lunch) if n != i}
        if chicken not in before.get("dinner", frozenset()):
            for j, d in enumerate(dinner):
                if (d not in daily_menu_copy.DINNER_ONLY and d not in DINNER_CHICKEN
                        and d not in before.get("lunch", frozenset()) and kind(d) not in lunch_kinds
                        and kind(chicken) not in {kind(x) for n, x in enumerate(dinner) if n != j}):
                    lunch[i], dinner[j] = d, chicken
                    return
        same_kind = frozenset(m.name for m in MENU_POOL if kind(m.name) in lunch_kinds)
        used = frozenset(x for menus in picked.values() for x in menus)
        again = pick_one("lunch", 12, day, before.get("lunch", frozenset()), used, 1, DINNER_CHICKEN | same_kind)
        if again:
            lunch[i] = again[0]

    def _prefer_breakfast_native(picked: dict[str, list[str]], before: dict[str, frozenset[str]]) -> None:
        """12/17 정오님: 같은 날 아침에 점심형 메뉴, 점심에 아침형 메뉴가 나오면 서로 바꾼다.
        (예: 아침 중화잡채밥 + 점심 콩나물국밥 → 아침 콩나물국밥, 점심 중화잡채밥)"""
        breakfast, lunch = picked.get("breakfast", []), picked.get("lunch", [])
        if len(breakfast) != 2 or not lunch or breakfast[0] not in BREAKFAST_WIDENED:
            return
        b = breakfast[0]
        if b in before.get("lunch", frozenset()) or b in daily_menu_copy.DINNER_ONLY:
            return
        kind = (lambda n: _SIMILAR.get(menu_category(n), menu_category(n)))
        for i, l in enumerate(lunch):
            if (l in BREAKFAST_BAPSANG and l not in BREAKFAST_WIDENED
                    and l not in before.get("breakfast", frozenset())
                    and kind(l) != kind(breakfast[1]) and kind(b) not in {kind(x) for j, x in enumerate(lunch) if j != i}):
                breakfast[0], lunch[i] = l, b
                return

    # 무상태: 저장된 기록 없이 같은 규칙으로 지난 며칠을 다시 계산해 그제·어제 결과를 얻는다.
    # 이틀만 다시 계산하면 그 이틀이 실제로 보였던 것과 달라져(그 전날 기록이 빠지므로) 중복이 샌다.
    # 며칠 앞에서 시작하면 계산이 실제와 맞물린다.
    days: list[dict[str, list[str]]] = []
    for back in range(_MENU_LOOKBACK_DAYS, -1, -1):
        before = {m: frozenset(x for d in days[-2:] for x in d[m]) for m in daily_menu_copy.MEAL_KEYS}
        days.append(meals_for(target_date - timedelta(days=back), before))
    today = states.get(target_date)
    cards = [daily_menu_copy.compose_meal_card(meal, lucky_element, days[-1][meal], seed)
             for meal in daily_menu_copy.MEAL_KEYS]
    for card in cards:   # 화면에는 아직 내지 않는다(문구는 정오님 확인 뒤). 기록·시험용.
        card["menu_state"] = today
        card["menu_state_label"] = menu_state.LABELS.get(today) if today else None
    return cards


_MEAL_EXCLUDED = {
    "breakfast": frozenset(),   # 12/17 정오님: 스무디·주스도 아침 식사로
    "lunch": daily_menu_copy.DINNER_ONLY,
    "dinner": daily_menu_copy.LUNCH_ONLY,
}
_MENU_LOOKBACK_DAYS = 4   # 2일이면 어제 중복 3.8%, 4일이면 0.7% (25명 × 10일 × 점심·저녁)


def _wx(value) -> str:
    """constants 의 오행 표기를 한자(木火土金水)로 맞춘다."""
    table = {"wood": "木", "fire": "火", "earth": "土", "metal": "金", "water": "水",
             "목": "木", "화": "火", "토": "土", "금": "金", "수": "水"}
    return table.get(value, value)


def _with_ro(word: str) -> str:
    return josa(word, "으로/로")


def _safe_lunar(target_date: date) -> dict | None:
    """홈 머리의 음력·달 모양(11/8 A안). 실패해도 운세는 그대로 낸다."""
    try:
        return lunar_info(target_date)
    except Exception:  # pragma: no cover - 달력 라이브러리 예외 방어
        logging.getLogger(__name__).warning("음력 계산 실패 %s", target_date, exc_info=True)
        return None


def build_daily_fortune(
    core: MyeongriCoreResult,
    user_name: str,
    target_date: date,
    *,
    current_hour: int | None = None,
    account_key: str | None = None,
    recent_menus: frozenset[str] = frozenset(),
    used_cuisines: frozenset[str] = frozenset(),
    used_menus: frozenset[str] = frozenset(),
    include_menu: bool = True,
) -> dict:
    """Render one evidence-aware day without allowing shensha to decide it alone."""

    query = build_service_query(core, "daily_overall")
    timing = query["timing"]
    daily = timing["daily"]
    monthly = timing["monthly"]
    annual = timing["annual"]
    cycle = timing.get("luck_cycle") or {}
    daily_god = daily["ten_god"]
    monthly_god = monthly.get("ten_god")
    annual_god = annual.get("ten_god")
    daily_pillar = daily["pillar"]
    ganji_han = daily_pillar["ganji"]
    ganji_display = f"{GAN_KO[ganji_han[0]]}{ZHI_KO[ganji_han[1]]}({ganji_han})"
    daily_element = daily_pillar["stem_element"]

    relations = _daily_relationships(query)
    supportive = [item for item in relations if item.get("type") in _SUPPORT_RELATIONS]
    tensions = [item for item in relations if item.get("type") in _TENSION_RELATIONS]
    supportive_count, tension_count = _independent_relation_counts(relations)
    shensha = _daily_shensha(core)
    balance = natal_balance(core)
    blend = daily_blend(balance, daily_element, daily_pillar["ganji"][1])
    # 코어가 확정한 방향이 있으면 그것을, 없으면 원국 균형 + 오늘 일진을 함께 본 추정을 쓴다.
    lucky_element = _lucky_element(query, blend["element"])
    tongguan = tongguan_day(core, daily_pillar["ganji"][1])
    if tongguan and not query["semantic_state"].get("favorable_elements"):
        lucky_element = tongguan["element"]   # 충 날은 두 기운을 잇는 오행이 오늘의 보완 오행
    # 오늘의 행운 색 두 번째 칸(2026-11-05): 오늘 혼합 순위에서 첫 칸 다음 오행. 원국 고정값이 아니다.
    lucky_second_element = next(e for e in blend["order"] if e != lucky_element)
    timing_element_weights = _menu_timing_element_weights(timing, query["semantic_state"], balance)
    confidence = str(query["semantic_state"].get("confidence", "undetermined"))
    evaluation = _score(core, ganji_han, target_date)
    score, grade = evaluation["score"], evaluation["grade"]
    rx = daily_rx.render_day(core, account_key or core.input.birth_date.isoformat(), target_date, evaluation)
    domain_note = rx["domain_note"]
    mode_badge = f"{grade} {score}점" + (f" · {domain_note['domain']}운 {domain_note['kind']}" if domain_note else "")

    operation = _primary_operation(query)
    operation_name = operation.get("operation", "unconfirmed")
    # 오늘의 행운 카드(아이템·숫자·방위)와 부적은 행운 색 1칸과 같은 오행(2026-11-12 정오님).
    # 음식 카드는 lucky_element(오늘 혼합)를 그대로 쓴다 — 음식 파트 결정 전이라 건드리지 않는다.
    luck = luck_card_element(core, tongguan)
    luck_element = luck["element"]
    picked = lucky_items.pick(daily_god, luck_element, target_date, core.input.gender,
                              account_key or core.input.birth_date.isoformat())
    item = picked["name"]
    element = _ELEMENT_GUIDE[luck_element]
    talisman_title, talisman_power, talisman_type = _TALISMAN[luck_element]
    core_operation_confirmed = bool(query["synthesis"].get("favorable_operations"))
    core_element_confirmed = bool(query["semantic_state"].get("favorable_elements"))
    recommendation_confirmed = core_operation_confirmed and core_element_confirmed
    # 화면에는 내지 않는다(11/12 정오님: 이유는 달지 않는다). 근거 기록용.
    item_reason = f"{picked['day_phrase']}이라 고른 {element['ko']} 기운의 참고 아이템, {ida(item)}."
    menu_selection = (daily_choices(core.input, target_date, timing_element_weights, account_key)
                      if include_menu else dict(menus=[], meals=[], pool_size=0, pool_version=None,
                                                reason='', season=None, meal_period=None))

    seed = seed_from(target_date.isoformat(), account_key or core.input.birth_date.isoformat(), "daily")
    menu_curation = _menu_curation(
        core, target_date, current_hour, account_key, lucky_element, operation_name,
        daily_pillar["ganji"], timing_element_weights, query, recent_menus, seed,
    ) if include_menu else []

    scenario = select_daily_scenario(query)
    guidance = build_daily_guidance(query, daily_god, relations, scenario=scenario)
    topics = select_daily_topics(query, relations, shensha, scenario=scenario)
    overall = select_overall_domains(core, "daily")
    narrative = render_overall(overall)
    # Supporting stars retain their practical note, never the power to select
    # or reorder a life domain. Avoid restating a subject already in the body.
    represented = {p["domain"] for p in narrative["subjects"]}
    note_domains = {"reflection": "self", "learning": "learning", "relationships": "relationships",
                    "movement": "change", "rest": "wellbeing"}
    extra_notes = [n["text"] for n in topics["evidence"]["notes"]
                   if n["origin"].startswith("shensha:")
                   and note_domains.get(n["topic"], n["topic"]) not in represented
                   and not (n["topic"] == "relationships" and "love" in represented)]
    extra_notes.extend(n["text"] for n in topics["evidence"]["notes"]
                       if n["status"] == "assessed" and n["origin"] == "timing:daily-conditions")
    lead = daily_copy.lead_key(overall["primary_domains"])
    tone = daily_copy.tone_key(supportive_count, tension_count)
    story_s, story_t, story_types = _story_relation_counts(relations)
    rel = daily_copy.relation_key(story_s, story_t, story_types)
    story = daily_copy.compose_story(lead, tone, seed, god=daily_god, rel=rel)
    story = daily_sections.enrich_story(story, daily_god, story.get("rel"), seed)   # v2 조립 실패 시의 폴백
    story = _story_v2(story, core, evaluation, rx, account_key or core.input.birth_date.isoformat(), target_date)
    time_tips = daily_copy.compose_tips(lead, seed, current_hour)
    outfit = daily_copy.compose_outfit(lucky_element)
    topics["evidence"]["legacy_primary_topic"] = topics["evidence"]["primary_topic"]
    topics["evidence"]["primary_topic"] = overall["primary_domains"][0] if overall["primary_domains"] else "balance"
    topics["evidence"]["primary_topics"] = overall["primary_domains"]
    topics["evidence"]["topic_basis"] = overall["version"]
    guidance["evidence"]["rendered_by"] = overall["version"]
    guidance["evidence"]["legacy_operation_analysis_only"] = True

    return {
        "engine_version": DAILY_FORTUNE_VERSION,
        "date": target_date.isoformat(),
        "day_ganji": ganji_display,
        "day_ganji_han": ganji_han,
        "lunar": _safe_lunar(target_date),
        "day_ten_god": _TEN_GOD_KO[daily_god],
        "copy_version": daily_copy.COPY_VERSION,
        "story": story,
        "time_tips": time_tips,
        "menu_curation": menu_curation,
        "menu_footnote": daily_menu_copy.FOOTNOTE,
        "outfit": outfit,
        "title": daily_copy.sanitize(narrative["title"]),
        "score": score,
        "grade": grade,
        "score_raw": evaluation["raw_int"],
        "score_items": [{"label": label, "weight": weight} for label, weight in evaluation["items"]],
        "confidence": evaluation["confidence"],
        "evidence_text": rx["evidence_text"],
        "rx_label": daily_rx.LABEL,
        # 11/13 오늘의 신살 한 줄(일지 기준 12신살). 이름이 화면에 나오는 곳은 여기뿐이고, 본문은 장면으로만 말한다
        "shinsal": daily_shinsal.note(core, target_date) if target_date >= daily_shinsal.EPOCH else None,
        "rx_text": rx["rx_text"],
        "rx_items": rx.get("rx_items"),   # 12/10 피할 것 1 · 할 것 1 (12/24, 화면은 이 목록을 쓰고, rx_text 는 옛 화면용)
        "domain_note": domain_note,
        "badge": mode_badge,
        "mode_badge": mode_badge,
        "badge_style": _badge_style(grade),
        "advice": daily_copy.sanitize(" ".join([narrative["advice"]] + extra_notes)),
        "time_flow": daily_copy.sanitize_any(narrative["time_flow"]),
        "unified_advice": daily_copy.sanitize(narrative["unified_advice"]),
        "mindset": daily_copy.sanitize(narrative["title"]),
        "action": daily_copy.sanitize(narrative["unified_advice"]),
        "lucky_element": lucky_element,
        "natal_balance_element": balance["primary"],
        "lucky_second_element": lucky_second_element,
        "tongguan": tongguan,
        "luck_element": luck_element,
        "lucky_item": item,
        "lucky_item_reason": item_reason,
        "lucky_number": element["numbers"],
        "lucky_direction": f"{element['direction']} ({element['ko']} 기운)",
        "recommended_menu": menu_selection["menus"][0] if menu_selection["menus"] else '',
        "recommended_menus": menu_selection["menus"],
        "recommended_meals": menu_selection["meals"],
        "recommended_menu_reason": daily_copy.sanitize(menu_selection["reason"]),
        "menu_pool_size": menu_selection["pool_size"],
        "menu_pool_version": menu_selection["pool_version"],
        "menu_context": {
            "season": menu_selection["season"],
            "meal_period": menu_selection["meal_period"],
        },
        "talisman": {
            "title": talisman_title,
            "power": talisman_power,
            "desc": (
                f"오늘의 보완 방향인 {element['ko']} 기운을 상징적으로 담은 일일 부적이에요."
                if recommendation_confirmed else
                f"타고난 균형과 오늘의 기운을 함께 본 {element['ko']} 기운을 상징적으로 담은 일일 부적이에요."
            ),
            "talisman_type": talisman_type,
            # 11/17 부적 v2: 화면은 이 명세만으로 그림을 그린다(제목·힘·설명은 더는 보이지 않는다)
            "spec": daily_talisman.for_day(
                core, grade=grade, domain_note=domain_note, luck_element=luck_element,
                account_key=account_key or core.input.birth_date.isoformat(), d=target_date),
        },
        "supporting_shensha": [_SHENSHA_KO[name][0] for name in shensha],
        "evidence_summary": {
            "overall": overall,
            "guidance": guidance["evidence"],
            "topics": topics["evidence"],
            "scope": query["scope"],
            "daily_ten_god": daily_god,
            "daily_relationship_types": list(dict.fromkeys(item["type"] for item in relations)),
            "independent_supportive_relations": supportive_count,
            "independent_tension_relations": tension_count,
            "primary_operation": operation_name,
            "lucky_element": lucky_element,
            "luck_card": {"element": luck_element, "rule": luck["rule"], "source": luck["source"],
                          "item_key": picked["key"], "item_candidates": picked["candidates"],
                          "items_version": lucky_items.ITEMS_VERSION},
            "lucky_recommendation_basis": {
                "core_operation_confirmed": core_operation_confirmed,
                "element_source": "core_favorable" if core_element_confirmed else "natal_balance_plus_daily",
                "element_balance": {"natal": balance, "daily": blend},
                "recommendation_confirmed": recommendation_confirmed,
                "fallback_is_not_a_prescription": not recommendation_confirmed,
            },
            "confidence": confidence,
            "score": {"version": daily_score.SCORE_VERSION, "raw": evaluation["raw"], "items": evaluation["items"],
                      "domain": evaluation["domain"], "standout": evaluation["standout"],
                      "evidence_key": rx["evidence_key"], "rx_element": rx["rx_element"], "rx_version": daily_rx.RX_VERSION},
            "shensha_is_supporting_only": True,
        },
    }
