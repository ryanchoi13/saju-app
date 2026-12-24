"""건강·웰빙 테마운 (4단 구조 · 2,900원 페이월). 의료 서비스가 아니라 '생활 리듬' 풀이다.

1단 에너지 흐름 진단 · 2단 컨디션 함정 → 무료
3단 바이오리듬 타이밍 · 4단 생활 활력 3원칙 → is_unlocked=True 일 때만 본문을 만든다.

보안 원칙은 career.py / love.py 와 같다.
- 잠금 상태에서는 3·4단 '본문'을 HTML, evidence_summary, 반환 dict 어디에도 싣지 않고 월별 계산도 하지 않는다.
- is_unlocked 는 키워드 전용이며 `is True` 로만 비교한다. (status 계열 문자열이 참값으로 읽혀 전부 열리는 사고 방지)
- is_unlocked 는 서버가 결제 내역으로 계산해 넘겨야 하며, 해제된 결과를 캐시할 때는 키에 해제 여부를 넣을 것.

의료 주장 금지:
- build_service_query 가 medical_claim_allowed 를 False 로 주지 않으면 ValueError (기존 가드 유지).
- 카피 은행은 tests/test_health.py 가 find_medical_flagged 로 전수 검사하고,
  엔진 밖에서 온 문장은 여기서 health_copy.sanitize 로 한 번 더 거른다.
"""

from __future__ import annotations

from app.engine.services.theme_voice import month_text, with_hashtags

from html import escape

from app.engine.core.models import MyeongriCoreResult
from app.engine.calendar import to_solar
from app.engine.semantic import build_service_query
from app.engine.semantic.applied import recommended_directions
from app.engine.services.applied_guidance import state_basis
from app.engine.services.annual_copy import seed_from
from app.engine.services import health_copy as copy
from app.engine.services import theme_timing
from app.engine.services import health_sections as sec
from app.engine.services.need_reason import need_reason
from app.engine.services.theme_core import CLASH
from app.engine.services import daily_score
from app.engine.services.daily_score import calendar_ganji
from app.engine.services.element_balance import composition, element_tiers, natal_balance
from app.engine.constants import GAN_KO, GAN_WUXING, ZHI_KO, ZHI_WUXING
from app.engine.facts.hidden_stems import get_hidden_stems
from datetime import date

HEALTH_NARRATIVE_VERSION = "health-v3.2"  # 11/15: 12달 보통 달에도 한 줄.  11/13: 체질·강한 곳·음식·운동·나이·계절·12달·개운

_STRENGTH = {
    "extremely_weak": "매우 신약", "weak": "신약",
    "balanced": "중화에 가까움", "strong": "신강",
    "extremely_strong": "매우 신강",
}
_CLIMATE = {
    "very_cold_wet": "매우 차고 습한 환경", "cold_wet": "차고 습한 환경",
    "cool_balanced": "서늘하나 한난조습이 비교적 고른 환경",
    "cool_dry": "서늘하고 건조한 환경", "mild_wet": "온화하나 습한 환경",
    "mild_balanced": "한난조습이 비교적 고른 환경",
    "warm_dry": "따뜻하고 건조한 환경", "hot_dry": "덥고 건조한 환경",
    "very_hot_dry": "매우 덥고 건조한 환경",
}
_BOTTLENECK = {
    "structural_damage": "생활의 기본 틀이 외부 변화와 충돌할 때 리듬이 흔들리는 구조",
    "climate_extreme": "한난조습의 치우침을 먼저 완화해야 하는 구조",
    "conflict": "여러 요구와 역할이 동시에 경쟁해 소모가 커지는 구조",
    "blocked_flow": "활동과 회복의 전환이 매끄럽지 않아 일정 조절이 필요한 구조",
    "bound_element": "한 역할이나 관계에 에너지가 오래 묶이지 않도록 점검할 구조",
    "unstable_root": "기초 체력·시간·도움 자원을 먼저 확보해야 하는 구조",
    "deficiency": "무리한 확장보다 회복 여력을 우선해야 하는 구조",
    "excess": "강한 추진력을 규칙적인 활동과 휴식으로 나누어 써야 하는 구조",
    "no_critical_bottleneck": "현재 규칙에서 우선순위가 높은 구조적 병목은 확인되지 않음",
}
_OPERATION = {
    "warm": "차갑고 정체되는 생활 패턴을 피하고 일정한 수면·식사·움직임으로 리듬을 덥히기",
    "cool": "과열된 일정과 긴장을 오래 끌지 않고 활동 사이에 회복 시간을 두기",
    "moisten": "건조한 환경과 과도한 소모를 피하고 수분·휴식 환경을 꾸준히 관리하기",
    "stabilize": "불규칙한 생활을 줄이고 가벼운 활동과 휴식의 시간을 일정하게 맞추기",
    "support": "해야 할 일을 늘리기 전에 수면·식사·도움받을 자원을 먼저 확보하기",
    "drain": "쌓인 에너지를 무리 없는 규칙적 활동과 실제 결과물로 분산하기",
    "mediate": "서로 충돌하는 일정 사이에 전환·정리 시간을 두어 과부하를 줄이기",
    "protect": "생활의 기본 루틴을 먼저 지키고 큰 변화는 한 번에 겹치지 않게 하기",
    "resolve_conflict": "동시에 맡은 역할의 우선순위를 정하고 불필요한 부담을 덜어내기",
    "release_binding": "한 역할에 시간과 신경이 오래 묶이지 않는지 주기적으로 점검하기",
    "preserve_balance": "현재 유지되는 균형을 무리한 보완이나 극단적인 습관으로 흔들지 않기",
}
# 월별 흐름에서 '컨디션' 신호로 읽을 도메인. (엔진의 실제 의미와 다르면 여기를 고친다.)
# 대운 리듬 문구. reading_editorial.cycle_focus 가 이 이름으로 임포트한다(삭제 금지).
_CYCLE_RHYTHM = {
    "peer": "자기 주도 일정이 늘기 쉬워, 혼자 감당하는 범위와 휴식 경계를 함께 정하는 일",
    "rob_wealth": "경쟁·협업으로 생활 리듬이 흔들리지 않도록 시간과 부담을 나누는 일",
    "eating_god": "꾸준한 활동·식사·돌봄의 리듬을 생활에 정착시키는 일",
    "hurting_officer": "변화와 표현에 에너지를 많이 쓸 때 회복 시간을 함께 확보하는 일",
    "direct_wealth": "일정·지출·생활 습관을 측정 가능한 방식으로 관리하는 일",
    "indirect_wealth": "활동 범위가 넓어질수록 무리한 약속과 이동을 조절하는 일",
    "direct_officer": "책임이 늘어도 기본 생활 루틴을 뒤로 미루지 않는 일",
    "seven_killings": "압박과 빠른 결정이 이어질 때 긴장과 휴식의 전환을 의식하는 일",
    "direct_resource": "수면·휴식·배움처럼 회복을 돕는 시간을 안정적으로 확보하는 일",
    "indirect_resource": "생각이 많아질 때 정보 탐색과 실제 휴식을 구분하는 일",
}

_MONTH_DOMAINS = ("wellbeing", "enjoyment")


def _uncertainty(core: MyeongriCoreResult) -> str:
    if not core.uncertainty.time_unknown:
        return ""
    return """
    <div style="background:#FFF7ED;border:1px solid #FED7AA;padding:12px 14px;border-radius:12px;margin-top:12px;">
      <div style="font-size:13px;font-weight:800;color:#9A3412;">생시 미상 안내</div>
      <p style="font-size:12.5px;color:#7C2D12;margin:5px 0 0;line-height:1.65;">시주에 따라 기운의 세기와 일부 구조가 달라질 수 있어, 여러 시주에서 공통으로 유지되는 환경과 흐름을 중심으로 설명했어요.</p>
    </div>"""


def _operation_lines(query: dict) -> list[str]:
    """유료 근거 박스용. 엔진 방향 라벨을 문장으로 옮기되 의학 표현이 들면 건너뛴다."""
    operations = recommended_directions(query["applied_state"])
    labels = list(dict.fromkeys(
        _OPERATION[item["operation"]] for item in operations if item.get("operation") in _OPERATION))
    return [x for x in labels[:3] if not copy.find_medical_flagged(x)]


# ---------------------------------------------------------------------------
# 3단 계산: 월별 흐름 점수 (유료 전용). 점수 규칙은 career 와 같다.
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# HTML 조각
# ---------------------------------------------------------------------------
_BOX = "border:1px solid #E2E8F0;border-radius:12px;padding:12px 14px;background:#FFFFFF;"
_SKELETON = (
    '<div data-locked-body="true" aria-hidden="true" style="filter:blur(3px);margin-top:8px;opacity:.55;">'
    '<span style="display:block;height:9px;margin:6px 0;border-radius:5px;background:#CBD5E1;"></span>'
    '<span style="display:block;height:9px;margin:6px 0;border-radius:5px;background:#CBD5E1;width:92%;"></span>'
    '<span style="display:block;height:9px;margin:6px 0;border-radius:5px;background:#CBD5E1;width:78%;"></span>'
    '</div>'
)


def _tier1_html(t1: dict) -> str:
    return (
        '<section data-health-tier="1" data-paywall="free"><h2>내 몸의 에너지는 어떻게 흐를까</h2>'
        f'<h3>{escape(t1["headline"])}</h3><p>{escape(t1["body"])}</p></section>')


def _tier2_html(boxes: list[dict]) -> str:
    items = "".join(
        f'<div data-health-trap="{i}" style="{_BOX}">'
        f'<strong>{escape(b["title"])}</strong><p style="margin:4px 0 0;">{escape(b["text"])}</p></div>'
        for i, b in enumerate(boxes, start=1))
    return (
        '<section data-health-tier="2" data-paywall="free"><h2>지칠 때 내가 되풀이하는 습관 2가지</h2>'
        f'<div style="display:grid;gap:8px;">{items}</div></section>')


def _boundary_html() -> str:
    return ('<hr data-paywall-boundary="health" '
            'style="border:0;border-top:1px dashed #94A3B8;margin:18px 0;">')


def _section(key: str, title: str, body: str) -> str:
    return f'<section data-health-section="{key}" data-paywall="unlocked"><h2>{escape(title)}</h2>{body}</section>'


def _p(text: str, attr: str = "") -> str:
    return f'<p{attr}>{escape(text)}</p>' if text else ""


def _locked_html() -> str:
    # 11/14: 잠긴 목록도 풀이 안 번호(01·02 무료 칸 다음 03부터)와 같게 매긴다.
    titles = "".join(f'<li data-health-locked="{k}"><span class="locked-num">{i:02d}</span> {escape(t)}</li>' for i, (k, t) in enumerate(sec.LOCKED_SECTIONS, 3))
    return (
        '<section data-health-tier="3" data-paywall="locked" data-locked="true" '
        'style="border:1px dashed #94A3B8;border-radius:12px;background:#F8FAFC;padding:14px;margin-bottom:8px;">'
        f'<div style="font-size:12px;color:#64748B;font-weight:800;">🔒 {escape(copy.LOCK_LABEL)}</div>'
        '<h2 style="margin:4px 0 0;">이어지는 풀이</h2>'
        f'<p data-health-teaser="3" style="margin:6px 0 0;">{escape(sec.LOCKED_TEASER)}</p>'
        f'<ul data-locked-toc style="list-style:none;padding-left:0;margin:6px 0 0;">{titles}</ul>{_SKELETON}</section>'
        f'<a href="{copy.PAYWALL_HREF}" data-paywall-cta="theme-health" style="display:inline-block;margin-top:6px;'
        'padding:10px 16px;border-radius:10px;background:#2D6A4F;color:#fff;font-weight:700;text-decoration:none;">'
        f'{escape(copy.cta_label())}</a>')


def _items(key: str, items: list[str]) -> str:
    return "<ul>" + "".join(f'<li data-health-{key}="{i}">{escape(t)}</li>' for i, t in enumerate(items, 1)) + "</ul>"


def _unlocked_html(d: dict, bullets: list[str]) -> str:
    out = [
        _section("const", sec.CONST_HEADING, _p(d["const"]) + _p(d["const_climate"]) + _p(d["share"], ' class="reading-caption"')),
        _section("body", sec.BODY_HEADING, _p(sec.BODY_LEAD) + (_items("body", d["body"]) if d["body"] else _p(sec.BODY_EVEN))),
        _section("food", sec.FOOD_HEADING, "".join(_p(t) for t in d["food"])),
        _section("move", sec.MOVE_HEADING, _p(d["move"][0]) + _p(d["move"][1])),
        _section("age", sec.AGE_HEADING, _p(sec.AGE_LEAD) + (_items("age", d["age"]) if d["age"] else _p(sec.AGE_NONE)) + _p(d["age_now"])),
        _section("season", sec.SEASON_HEADING, "".join(_p(t) for t in d["season"])),
    ]
    rows = "".join(
        f'<li data-health-month="{m["y"]}-{m["m"]:02d}" data-month-grade="{m["grade"]}">'
        f'<strong>{escape(m["display"])} · {escape(m["label"])}</strong> {escape(m["line"])}</li>' for m in d["months"])
    keys = "".join(
        f'<div data-health-key-month="{k["y"]}-{k["m"]:02d}" style="{_BOX}"><strong>{escape(k["display"])} · {escape(k["label"])}</strong>'
        f'<p style="margin:4px 0 0;">{escape(k["text"])}</p></div>' for k in d["keys"])
    out.append(_section("months", "앞으로 12개월 컨디션",
                        f'<p class="reading-caption">{escape(d["month_caption"])}</p>'
                        + f'<ul style="padding-left:18px;">{rows}</ul>'
                        + (f'<h3>눈여겨볼 달</h3><div style="display:grid;gap:8px;">{keys}</div>' if keys else _p(sec.NO_KEY_MONTH))))
    out.append(_section("kaiun", sec.KAIUN_HEADING, _p(d["kaiun"])))
    items = "".join(f'<li data-health-action="{i}">{escape(b)}</li>' for i, b in enumerate(bullets, start=1))
    out.append(f'<section data-health-section="actions" data-health-tier="4" data-paywall="unlocked"><h2>생활 활력 3원칙</h2><ol>{items}</ol></section>')
    return "".join(out)


# ---------------------------------------------------------------------------
# v3 계산 (유료). 잠금 상태에서는 부르지 않는다.
# ---------------------------------------------------------------------------
EXCESS, DEFICIENT = 35, 10


def constitution(core: MyeongriCoreResult) -> tuple[dict, list[str], list[str]]:
    """원국 오행 비율과 넘치는·모자란 오행. 평생운세 '몸과 쉼'도 이 결과를 쓴다(12/24)."""
    comp = composition(core)
    return (comp, sorted((e for e in comp if comp[e] >= EXCESS), key=lambda e: -comp[e]),
            sorted((e for e in comp if comp[e] < DEFICIENT), key=lambda e: comp[e])[:2])


def _normal_line(pool, common, start, used):
    """보통 달 한 줄: 그달 무리 두 줄 중 안 쓴 것 → 공통 줄 중 안 쓴 것 순서(빈 줄·같은 문장 반복 없이)."""
    return (_pick_line(pool, start, used) or _pick_line(common, start, used)
            or pool[start % len(pool)])


def _pick_line(pool, start, used):
    """아직 안 쓴 변형을 고른다. 다 썼으면 빈 줄(그 달은 등급만 보인다)."""
    for i in range(len(pool)):
        line = pool[(start + i) % len(pool)]
        if line not in used:
            used.add(line)
            return line
    return ""


def _compose_v3(core: MyeongriCoreResult, name: str, climate: str, strength: str | None, seed: int,
                fixed_year: int | None) -> dict:
    comp, excess, weak = constitution(core)
    tiers = element_tiers(core)["tiers"]
    ranking = natal_balance(core)["ranking"]
    good = [e for e in ranking if tiers[e] == "good"][:2]
    hot = climate == "hot"      # 뜨거운 사주에는 필요한 기운도 덥지 않은 방법으로 권한다(12/24)
    mid = [e for e in sorted(comp, key=lambda e: -comp[e]) if DEFICIENT <= comp[e] < EXCESS]

    # 3 체질
    if excess and weak:
        const = sec.CONST_MIX.format(name=name, many=sec.names(excess), few=sec.names(weak),
                                     ga1=sec.ga(excess[-1]), ga2=sec.ga(weak[-1]))
    elif excess:
        const = sec.CONST_MANY_ONLY.format(name=name, many=sec.names(excess), ga1=sec.ga(excess[-1]))
    elif weak:
        const = sec.CONST_FEW_ONLY.format(name=name, few=sec.names(weak), ga2=sec.ga(weak[-1]))
    else:
        const = sec.CONST_EVEN.format(name=name)
    share = sec.CONST_SHARE.format(line=" · ".join(f"{sec.ELEMENT_NAME[e]} {round(comp[e])}%" for e in "木火土金水"))

    # 4 몸
    body = []
    if mid:
        body.append(sec.STRONG_LINE.format(el=sec.ELEMENT_NAME[mid[0]], organ=sec.ORGAN[mid[0]]))
    body += [sec.EXCESS_LINE.format(el=sec.ELEMENT_NAME[e], ga=sec.ga(e), organ=sec.ORGAN[e], care=sec.EXCESS_CARE[e]) for e in excess]
    body += [(sec.WEAK_LINE_AGAIN if i else sec.WEAK_LINE).format(el=sec.ELEMENT_NAME[e], ga=sec.ga(e), organ=sec.ORGAN[e],
                                                                    care=(hot and sec.WEAK_CARE_HOT.get(e)) or sec.WEAK_CARE[e])
             for i, e in enumerate(weak)]
    if not excess and not weak:
        body = []

    # 5 음식
    if good:
        parts = [sec.FOOD_HOT[e] if hot and e in sec.FOOD_HOT else sec.FOOD_ITEM.format(el=sec.ELEMENT_NAME[e], taste=sec.TASTE[e], eul="을", food=sec.FOOD[e]) for e in good]
        food = [sec.FOOD_LEAD,
                f"{name}님에게 필요한 기운은 {sec.names(good)}{sec.copula(good[-1])}. " + (need_reason(core, good) + " " if need_reason(core, good) else "") + ", ".join(parts)
                + ("이" if (ord(parts[-1][-1]) - 0xAC00) % 28 else "가") + " 몸에 잘 맞아요."]
        red = [e for e in excess if e not in good]
        if red:
            food.append(sec.FOOD_REDUCE.format(el=sec.ELEMENT_NAME[red[0]], taste=sec.TASTE[red[0]], eun="은"))
    else:
        food = [sec.FOOD_NONE]
    if climate in sec.FOOD_CLIMATE:
        food[-1] = food[-1] + " " + sec.FOOD_CLIMATE[climate]
    food.append(sec.FOOD_DALHA)

    # 6 운동
    sk = copy.strength_key(strength)
    move = [sec.MOVE_CLIMATE[climate], sec.MOVE_STRONG_HOT if hot and sk == "strong" else sec.MOVE_STRENGTH[sk]]

    # 7 나이
    p = core.natal_facts.pillars
    birth = to_solar(core.input.birth_date, core.input.calendar_type, core.input.is_leap_month)
    this_year = theme_timing.window_start(core)[0]
    age_now = this_year - birth.year + 1
    age, now_line, age_ev, age_kinds = [], "", [], []
    for c in (core.timing.luck_cycle or {}).get("cycles", []):
        if c.get("end_age", 0) < 18 or c.get("start_age", 0) > 77:
            continue
        stem, branch = c["pillar"]["stem"], c["pillar"]["branch"]
        se, be = GAN_WUXING[stem], GAN_WUXING[get_hidden_stems(branch).stems[0].stem]
        gz = GAN_KO.get(stem, "") + ZHI_KO.get(branch, "")
        why = None
        if tiers[se] == "avoid":
            why = sec.AGE_WHY["avoid"]
        elif se in excess or (be in excess and be == se):
            el = se if se in excess else be
            why = sec.AGE_WHY["excess"].format(el=sec.ELEMENT_NAME[el], ga=sec.ga(el))
        else:
            hit = next((k for k in ("day", "month") if p.get(k) is not None and CLASH[p[k].branch] == branch), None)
            if hit:
                why = sec.AGE_WHY["clash"].format(pos=sec.POS_NAME[hit], ganji=gz)
        recover = why is None and tiers[se] == "good" and tiers[be] != "avoid"
        span = f'{c["start_age"]}~{c["end_age"]}세'
        state = "caution" if why else ("recover" if recover else "plain")
        if why:
            first = not any(x.startswith("caution:") for x in age_kinds)
            age.append(sec.AGE_CAUTION.format(span=span, ganji=gz, why=why) + (" " + sec.AGE_CAUTION_TIP if first else ""))
            age_kinds.append("caution:" + span)
        elif recover:
            nth = sum(x.startswith("recover:") for x in age_kinds)
            lines = (sec.AGE_RECOVER, sec.AGE_RECOVER_AGAIN, *sec.AGE_RECOVER_MORE)
            age.append(lines[nth if nth < 4 else 2 + nth % 2].format(span=span, ganji=gz))
            age_kinds.append("recover:" + span)
        if c["start_age"] <= age_now <= c["end_age"]:
            now_line = sec.AGE_NOW.format(span=span, state=sec.AGE_NOW_STATE[state])
        age_ev.append(dict(span=span, ganji=c["pillar"]["ganji"], state=state))

    # 8 계절
    season = []
    if excess:
        season.append(sec.SEASON_EXCESS.format(season=sec.SEASON[excess[0]], el=sec.ELEMENT_NAME[excess[0]]))
    both = sec.SEASON_BOTH.get((climate, weak[0])) if weak else None
    if both:
        season.append(both)
    elif weak:
        season.append(sec.SEASON_WEAK.format(season=sec.SEASON[weak[0]], el=sec.ELEMENT_NAME[weak[0]]))
    if climate in sec.SEASON_CLIMATE and not both:
        season.append(sec.SEASON_CLIMATE[climate])
    if not season:
        season = [sec.SEASON_EVEN]

    # 9 12개월
    start = (fixed_year, 1) if fixed_year else theme_timing.window_start(core)
    rows, prev, used = [], None, set()
    for y, m in theme_timing.window_months(start):
        target = date(y, m, 15)
        if target < birth:
            continue
        mg = calendar_ganji(target)[1]
        r = daily_score.evaluate(core, mg, target)
        h = r["domain_rules"]["건강"]
        grade = {"좋음": "good", "주의": "caution"}.get(h["tier"], "normal")
        # 넘치는 오행이 또 들어오는 것만으로는, 그 오행이 '피함'일 때만 주의로 본다(넘치는 오행이 둘인 사주는 절반이 주의가 됐다)
        if grade == "caution" and h["bad"] == ["넘치는 오행이 또 들어옴"] and tiers[GAN_WUXING[mg[0]]] != "avoid":
            grade = "normal"
        reasons = h["good"] if grade == "good" else h["bad"] if grade == "caution" else []
        rows.append(dict(y=y, m=m, grade=grade, label=sec.GRADE_LABEL[grade], score=r["score"],
                         line=(_pick_line(sec.MONTH_LINE[grade], seed + m, used) if grade != "normal"
                               else _normal_line(sec.MONTH_NORMAL[GAN_WUXING[mg[0]]], sec.MONTH_NORMAL_COMMON, seed + m, used)),
                         reason=reasons[0] if reasons else None,
                         display=theme_timing.month_label(y, m, prev)))
        prev = y
    goods = sorted((r for r in rows if r["grade"] == "good"), key=lambda r: -r["score"])
    bads = sorted((r for r in rows if r["grade"] == "caution"), key=lambda r: r["score"])
    picked = ([goods.pop(0)] if goods else []) + ([bads.pop(0)] if bads else [])
    for r in sorted(goods + bads, key=lambda r: -abs(r["score"] - 75)):
        if len(picked) >= 3:
            break
        if r["reason"] not in {x["reason"] for x in picked}:
            picked.append(r)
    picked.sort(key=lambda r: (r["y"], r["m"]))
    keys = [dict(y=r["y"], m=r["m"], display=f'{r["y"]}년 {r["m"]}월', label=r["label"],
                 text=month_text(sec.HEALTH_REASON.get(r["reason"], ""), sec.HEALTH_ADVICE.get(r["reason"], ""), r["m"], r["grade"]))
            for r in picked if sec.HEALTH_REASON.get(r["reason"])]

    # 10 개운
    mild = {e: sec.KAIUN_HOT[e] for e in good if hot and e in sec.KAIUN_HOT}
    kaiun = ((sec.KAIUN_LINE_HOT if mild else sec.KAIUN_LINE).format(
                 name=name, items=", 그리고 ".join(mild.get(e) or sec.KAIUN[e] for e in good)) if good
             else sec.KAIUN_NONE.format(name=name))
    return dict(const=const, const_climate=sec.CONST_CLIMATE[climate], share=share, body=body, food=food, move=move,
                age=age[:6], age_now=now_line, season=season, months=rows, keys=keys,
                month_caption=sec.MONTH_CAPTION.format(y=start[0], m=start[1]), kaiun=kaiun,
                evidence=dict(composition={e: round(v, 1) for e, v in comp.items()}, tiers=tiers, good=good,
                              excess=excess, weak=weak, ages=age_ev,
                              months=[dict(month=f'{r["y"]}-{r["m"]:02d}', grade=r["grade"], reason=r["reason"]) for r in rows]))


def build_lifetime_health_report(
    core: MyeongriCoreResult,
    user_name: str,
    *,
    is_unlocked: bool = False,
    year: int | None = None,
) -> dict:
    """Render non-medical lifestyle-rhythm guidance from the health query profile."""
    unlocked = is_unlocked is True
    query = build_service_query(core, "health")
    if query["constraints"].get("medical_claim_allowed") is not False:
        raise ValueError("건강 생활흐름 리포트는 의료 주장 금지 설정이 필요해요.")
    name = escape(user_name or "회원")
    fixed_year = year
    year = year or theme_timing.window_start(core)[0]

    strength = query["synthesis"].get("strength_state")
    climate_raw = (query["diagnostics"].get("climate") or {}).get("conclusion")
    pathology_raw = (query["diagnostics"].get("pathology") or {}).get("conclusion")
    climate = copy.climate_key(climate_raw)
    pathology = copy.pathology_key(pathology_raw)
    birth = to_solar(core.input.birth_date, core.input.calendar_type, core.input.is_leap_month)
    seed = seed_from(birth.isoformat(), "health", year)

    t1 = copy.compose_tier1(climate, strength, pathology)
    t2 = copy.compose_tier2(pathology, seed)

    evidence_summary = dict(
        natal=dict(strength=strength, climate=climate_raw, bottleneck=pathology_raw),
        copy_ids=dict(tier1=dict(climate=climate, pathology=pathology, strength=copy.strength_key(strength)),
                      tier2=[b["title"] for b in t2]),
    )

    evidence_extra = ""
    if unlocked:
        d = _compose_v3(core, user_name or "회원", climate, strength, seed, fixed_year)
        bullets = copy.compose_tier4(climate, strength)
        gated = _unlocked_html(d, bullets)
        evidence_summary["months"] = d["evidence"]["months"]
        evidence_summary["years"] = []
        evidence_summary["v3"] = {k: v for k, v in d["evidence"].items() if k != "months"}
        lines = _operation_lines(query)
        if lines:
            evidence_extra = "<p>" + "<br>".join(f"· {escape(x)}" for x in lines) + "</p>"
    else:
        gated = _locked_html()

    climate_text = _CLIMATE.get(climate_raw, "조후 환경 판정 보류")
    bottleneck_text = copy.sanitize(_BOTTLENECK.get(pathology_raw, "구조적 병목을 단정하기 어려운 상태"))
    evidence = (
        '<details class="reading-evidence"><summary>이 풀이의 근거 · 명리 용어 포함</summary>'
        '<h4>평생 생활 리듬의 구조</h4>'
        f'<p>{escape(_STRENGTH.get(strength, "판정 보류"))} · {escape(climate_text)}</p>'
        f'<h5>먼저 살필 기운의 병목</h5><p>{escape(bottleneck_text)}. {escape(copy.BOTTLENECK_NOTE)}</p>'
        f'{evidence_extra}</details>')

    content = (
        f'<div class="theme-reading" data-theme="health" data-narrative-version="{HEALTH_NARRATIVE_VERSION}" '
        f'data-copy-version="{copy.COPY_VERSION}" data-unlocked="{str(unlocked).lower()}">'
        + _tier1_html(t1) + _tier2_html(t2) + _boundary_html() + gated
        + evidence + _uncertainty(core)
        + f'<p class="reading-caption">{escape(copy.DISCLAIMER)}</p></div>')
    content = with_hashtags(content, core)
    return {
        "analysis_basis": state_basis(query["applied_state"]),
        "title": f"{name}님 정통 명리 건강·웰빙 생활흐름",
        "content": content,
        "narrative_version": HEALTH_NARRATIVE_VERSION,
        "copy_version": copy.COPY_VERSION,
        "is_unlocked": unlocked,
        "evidence_summary": evidence_summary,
    }
