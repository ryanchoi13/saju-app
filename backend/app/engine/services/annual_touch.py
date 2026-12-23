"""올해 운세 보강(2026-11-08) — 사람마다 근거가 다른 세 단락.

  A. 올해가 내 사주에 닿는 자리 : 올해 간지 × 원국(충·육합·반합·삼합·형·자형, 일간 천간충·합)
  B. 올해와 보완 기운          : '나의 사주' 화면과 같은 보완 기운(element_balance.natal_balance)
  C. 대운 속의 올해            : 지금 대운의 십성 무리 ↔ 올해 십성 무리의 생극, 몇 번째 해

설계: 프로젝트 문서 annual-year-boost-design-2026-11-08 (정오님 승인 11/8).
- 파·해는 쓰지 않는다(10/11 톤 판정에서 뺀 기준과 같음). 반합은 왕지(子午卯酉)가 낀 두 글자만
- 자리마다 관계 하나, 무게 순 최대 둘. 관계가 없으면 없다고 짧게 쓴다(지어내지 않음)
- 문체·길이·금기는 annual_v2.validate_year 가 함께 검사한다(문장 46자 이내, 시점 표현·얼버무림 금지)
- 엔진 코어는 건드리지 않고, 같은 입력이면 항상 같은 글
"""
from __future__ import annotations

from app.engine.constants import GAN_WUXING, ZHI_WUXING
from app.engine.services.lifetime_flow import (
    BRANCH_CLASH, BRANCH_SIX, PAIR_PUNISH, TRIPLES, STEM_CLASH, STEM_COMBINE, GOD_GROUP,
    _completes_punish, _completes_triple,
)

TOUCH_VERSION = "annual-touch-2"   # 11/8 근거 상자 + 분야 문장

READ = dict(zip("甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥",
                "갑을병정무기경신임계자축인묘진사오미신유술해"))
EL_LABEL = {"木": "목(木)", "火": "화(火)", "土": "토(土)", "金": "금(金)", "水": "수(水)"}
POS_NAME = {"year": "년지", "month": "월지", "day": "일지", "hour": "시지"}
WANG = set("子午卯酉")
SELF_PUNISH = set("辰午酉亥")


def _has_final(ch: str) -> bool:
    """글자(한자는 한글 읽기, 괄호 표기는 앞 글자)의 받침 여부."""
    syl = READ.get(ch, ch)[-1]
    code = ord(syl) - 0xAC00
    return 0 <= code < 11172 and code % 28 != 0


def _j(word: str, pair: str) -> str:
    """조사. pair 예: '과와', '이가', '은는', '을를'. 괄호 표기면 괄호 앞 글자로 판단."""
    base = word.split("(")[0] if "(" in word else word
    return word + (pair[0] if _has_final(base[-1]) else pair[1])


# ---------------------------------------------------------------------------
# A. 닿는 자리
# ---------------------------------------------------------------------------
WEIGHT = {"stem_clash": 5, "triple_punish": 4.5, "clash": 4, "triple": 3.5, "punish": 3,
          "six": 2.5, "half": 2, "self": 2, "stem_combine": 2}

ATTITUDE = {
    "clash": dict(
        year="윗사람·집안과 부딪히는 일은 한 박자 늦춰 대응하면 급한 마음이 식어요.",
        month="일터의 변화에 휩쓸리기보다 일의 순서를 먼저 정해 두면 중심이 잡혀요.",
        day="가까운 사람과 나누는 말은 평소보다 한 번 더 고르면 말이 부드럽게 닿아요.",
        hour="세워 둔 계획은 고집하기보다 고쳐 쓸 여지를 두면 숨이 트여요."),
    "six": dict(
        year="윗사람·집안과 이어진 인연을 가볍게 넘기지 않는 편이 나아요.",
        month="일터에서 함께할 사람을 고르는 눈을 믿어도 돼요.",
        day="가까운 관계에 마음을 쓴 만큼 든든한 편이 생겨요.",
        hour="미뤄 둔 계획을 다른 사람과 함께 다시 꺼내 보세요."),
    "half": dict(
        year="윗사람에게서 받은 것을 내 방식으로 다시 써 보세요.",
        month="일터에서 맡은 일의 방향을 한쪽으로 모아 보세요.",
        day="가까운 사람과 함께하는 시간에서 힘을 얻는 해예요.",
        hour="멀리 둔 계획 하나를 골라 구체적으로 적어 보세요."),
    "punish": dict(
        year="윗사람과 얽힌 일은 서로의 기준부터 확인하면 오해가 줄어요.",
        month="일터의 규칙과 약속을 평소보다 꼼꼼히 챙기면 갑자기 흔들리지 않아요.",
        day="가까운 사이일수록 서운함은 그때그때 꺼내야 오래 남지 않아요.",
        hour="계획을 몰아서 처리하기보다 나눠서 진행하면 하루가 덜 밀려요."),
    "self": dict(
        year="익숙한 방식을 되풀이하며 스스로를 몰아붙일 필요는 없어요.",
        month="같은 일을 되풀이하다 지치지 않게 속도를 조절해도 돼요.",
        day="가까운 사이에서도 혼자 쉬는 시간을 지켜 두면 숨 돌릴 여유가 남아요.",
        hour="욕심을 겹쳐 세우기보다 계획을 하나씩 끝내면 머리가 맑아져요."),
}
TRIPLE_ATTITUDE = {
    "木": "새로 시작하고 키워 가는 일에 힘을 모을 때예요.",
    "火": "드러내고 표현하는 일에 힘을 모으면 반응이 보여요.",
    "土": "벌여 둔 일을 묶고 다지는 데 힘을 모으면 남은 일이 보여요.",
    "金": "기준을 세우고 정리하는 일에 힘을 모으는 해예요.",
    "水": "배우고 살피며 흐름을 읽는 데 힘을 모으면 판단이 차분해져요.",
}
STEM_CLASH_ATTITUDE = "나를 흔드는 요구에는 기준부터 세우고 답하면 휘둘리지 않아요."
STEM_COMBINE_ATTITUDE = "끌리는 제안일수록 원래 목표와 맞는지 따져 보세요."
TRIPLE_PUNISH_ATTITUDE = "무리한 약속을 피하고 규칙을 평소보다 엄격히 지키는 쪽이 안전해요."
NO_TOUCH = ("올해 글자는 원국과 부딪히거나 묶이는 자리가 없어요.",
            "큰 흔들림 없이 타고난 결이 그대로 드러나는 해예요.")


def _triple_element(a: str, b: str) -> str | None:
    for chars, element in TRIPLES.items():
        if a in chars and b in chars:
            return element
    return None


def natal_touch(year_stem: str, year_branch: str, natal: dict[str, str], day_stem: str) -> list[dict]:
    """올해 간지가 원국에 닿는 관계. 무게 순 최대 2개, 자리마다 하나."""
    found: list[dict] = []
    if frozenset((year_stem, day_stem)) in STEM_CLASH:
        found.append(dict(kind="stem_clash", pos=None))
    elif frozenset((year_stem, day_stem)) in STEM_COMBINE:
        found.append(dict(kind="stem_combine", pos=None))
    if _completes_punish([year_branch], natal):
        found.append(dict(kind="triple_punish", pos=None))
    triples = _completes_triple([year_branch], natal)
    if triples:
        found.append(dict(kind="triple", pos=None, element=triples[0]))
    for pos in ("day", "month", "year", "hour"):          # 같은 무게면 일지 → 월지 → 년지 → 시지
        b = natal.get(pos)
        if not b:
            continue
        pair = frozenset((year_branch, b))
        if b == year_branch:
            if b in SELF_PUNISH:
                found.append(dict(kind="self", pos=pos, branch=b))
            continue
        if pair in BRANCH_CLASH:
            found.append(dict(kind="clash", pos=pos, branch=b))
        elif pair in PAIR_PUNISH:
            found.append(dict(kind="punish", pos=pos, branch=b))
        elif pair in BRANCH_SIX:
            found.append(dict(kind="six", pos=pos, branch=b))
        else:
            el = _triple_element(year_branch, b)
            if el and (year_branch in WANG or b in WANG) and el not in triples:   # 삼합이 완성되면 반합은 그 안에 든다
                found.append(dict(kind="half", pos=pos, branch=b, element=el))
    for f in found:
        f["weight"] = WEIGHT[f["kind"]] + (0.5 if f.get("pos") == "day" else 0) + (0.3 if f.get("pos") == "month" else 0)
    found.sort(key=lambda f: -f["weight"])
    return found[:2]


POS_PLAIN = {"year": "뿌리 자리(년지)", "month": "사회 자리(월지)", "day": "배우자 자리(일지)", "hour": "계획 자리(시지)"}
# 자리 관계 중 분야 풀이로 옮겨 쓰는 것: 일지 → 애정, 월지 → 일 (나머지는 근거 상자에만).
# 그래서 ATTITUDE 의 day 문장은 관계, month 문장은 일터 이야기로 쓴다.
POS_AREA = {"day": "love", "month": "work"}


def _lab(ch: str) -> str:
    return f"{ch}({READ[ch]})"


def touch_fact(t: dict, year_stem: str, year_branch: str, day_stem: str) -> str:
    """근거 상자용 — 무엇이 닿는지 쉬운 말로(괄호에 용어). 읽는 법을 함께 적는다."""
    k, Y = t["kind"], _lab(year_branch)
    if k == "stem_clash":
        return f"일간 {_j(_lab(day_stem), '과와')} 올해 천간 {_j(_lab(year_stem), '이가')} 정면으로 부딪혀요(천간충)."
    if k == "stem_combine":
        return f"일간 {_j(_lab(day_stem), '과와')} 올해 천간 {_j(_lab(year_stem), '이가')} 서로 끌어당겨요(천간합)."
    if k == "triple_punish":
        return f"올해 {_j(Y, '이가')} 원국의 두 글자와 만나 세 글자가 서로 긁어요(삼형)."
    if k == "triple":
        return f"올해 {_j(Y, '이가')} 원국의 두 글자와 모여 {EL_LABEL[t['element']]} 기운이 크게 모여요(삼합)."
    where = f"{POS_PLAIN[t['pos']]}의 {_j(_lab(t['branch']), '과와')}"
    return {
        "clash": f"{where} 올해 {_j(Y, '이가')} 정면으로 부딪혀요(충).",
        "six": f"{where} 올해 {_j(Y, '이가')} 서로 끌어당겨 묶여요(육합).",
        "half": f"{where} 올해 {_j(Y, '이가')} 반쯤 합쳐져 {EL_LABEL.get(t.get('element'), '')} 기운이 커져요(반합).",
        "punish": f"{where} 올해 {_j(Y, '이가')} 서로 긁는 관계예요(형).",
        "self": f"{where} 올해의 같은 글자가 겹쳐 스스로를 조여요(자형).",
    }[k]


def touch_attitude(t: dict) -> str:
    k = t["kind"]
    if k == "stem_clash":
        return STEM_CLASH_ATTITUDE
    if k == "stem_combine":
        return STEM_COMBINE_ATTITUDE
    if k == "triple_punish":
        return TRIPLE_PUNISH_ATTITUDE
    if k == "triple":
        return TRIPLE_ATTITUDE[t["element"]]
    return ATTITUDE[k][t["pos"]]


# ---------------------------------------------------------------------------
# B. 보완 기운
# ---------------------------------------------------------------------------
REASON = {
    "strong": "넘치는 힘을 덜어 주는 기운이 한 해 내내 흘러요.",
    "weak": "모자란 힘을 보태 주는 기운이 한 해 내내 흘러요.",
    "johu": "태어난 계절의 치우침을 바로잡는 기운이 들어와요.",
}


def balance_sentences(year_stem: str, year_branch: str, balance: dict, strength: str) -> tuple[str, list[str]]:
    ganji = year_stem + year_branch
    year_els = list(dict.fromkeys((GAN_WUXING[year_stem], ZHI_WUXING[year_branch])))
    ranking = balance["ranking"]
    side = "strong" if strength in {"strong", "extremely_strong"} else "weak" if strength in {"weak", "extremely_weak"} else "johu"
    for rank, label in ((0, "보완 기운"), (1, "두 번째 보완 기운")):
        if ranking[rank] in year_els:
            el = EL_LABEL[ranking[rank]]
            return ("support", [f"올해 {ganji}에는 {label} {_j(el, '이가')} 들어 있어요.", REASON[side]])
    overflow = [e for e in year_els if e in (balance.get("overflow") or [])]
    if overflow:
        el = EL_LABEL[overflow[0]]
        return ("overflow", [f"올해 {ganji}의 {_j(el, '은는')} 원국에 이미 넉넉한 기운이에요.",
                             "같은 기운이 더해지니 하던 방식을 덜어내 보세요."])
    avoid = [e for e in year_els if e in (balance.get("eokbu_avoid") or [])]
    if avoid and side == "strong":
        el = EL_LABEL[avoid[0]]
        return ("avoid", [f"올해 {ganji}의 {_j(el, '은는')} 강한 일간을 더 키우는 기운이에요.",
                          "힘이 넘칠수록 혼자 끌고 가기보다 나눠야 오래가요."])
    if avoid and side == "weak":
        el = EL_LABEL[avoid[0]]
        return ("avoid", [f"올해 {ganji}의 {_j(el, '은는')} 약한 일간의 힘을 빼는 기운이에요.",
                          "일을 늘리기보다 체력과 기반을 먼저 챙겨 두면 든든해요."])
    el = EL_LABEL[ranking[0]]
    return ("neutral", [f"올해 {ganji}의 기운은 보완 기운 {_j(el, '과와')} 겹치지 않아요.",
                        "보완 기운은 생활 속 색과 습관으로 채워 가면 돼요."])


# ---------------------------------------------------------------------------
# C. 대운 속의 올해
# ---------------------------------------------------------------------------
GROUP_ORDER = ("비겁", "식상", "재성", "관성", "인성")       # 앞이 뒤를 생한다
GROUP_DESC = {
    "비겁": "내 힘을 키우는", "식상": "드러내고 만드는", "재성": "벌고 꾸리는",
    "관성": "책임을 지는", "인성": "배우고 채우는",
}
ORDINAL = ("첫", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉", "열")
LINK = {
    "same": ("올해도 같은 결이 겹쳐 대운의 색이 더 짙어져요.",
             "한쪽으로 쏠리지 않게 다른 생활도 함께 챙겨 두면 숨 돌릴 여유가 남아요."),
    "year_feeds": ("올해의 {Y}{Yj} 대운의 {C}{Cj2} 키워 줘요.",
                   "올해 들인 노력이 대운의 큰 흐름에 보탬이 돼요."),
    "cycle_feeds": ("대운의 {C}{Cj} 올해의 {Y}{Yj2} 받쳐 줘요.",
                    "큰 흐름이 받쳐 주니 올해 일에는 힘을 아끼지 않아도 돼요."),
    "year_controls": ("올해의 {Y}{Yj} 대운의 {C}{Cj2} 다스려요.",
                      "대운이 주는 무게는 올해의 힘으로 풀어내는 쪽이 편해요."),
    "cycle_controls": ("대운의 {C}{Cj} 올해의 {Y}{Yj2} 눌러요.",
                       "올해 하고 싶은 일은 대운의 과제와 맞춰 고르면 고민이 줄어요."),
}
ROLE = {
    "peer": "비견", "rob_wealth": "겁재", "eating_god": "식신", "hurting_officer": "상관",
    "direct_wealth": "정재", "indirect_wealth": "편재", "direct_officer": "정관",
    "seven_killings": "편관", "direct_resource": "정인", "indirect_resource": "편인",
}


def _link(year_group: str, cycle_group: str) -> str:
    y, c = GROUP_ORDER.index(year_group), GROUP_ORDER.index(cycle_group)
    if y == c:
        return "same"
    if (y + 1) % 5 == c:
        return "year_feeds"
    if (c + 1) % 5 == y:
        return "cycle_feeds"
    if (y + 2) % 5 == c:
        return "year_controls"
    return "cycle_controls"


def cycle_sentences(cycle: dict | None, year: int, year_god: str | None,
                    year_stem: str, year_branch: str) -> tuple[str | None, list[str]]:
    if not cycle or not (cycle.get("pillar") or {}).get("ganji"):
        return None, []
    pillar = cycle["pillar"]
    cgod, cgroup = cycle.get("ten_god"), GOD_GROUP.get(cycle.get("ten_god") or "")
    ygroup = GOD_GROUP.get(year_god or "")
    if not cgroup:
        return None, []
    ganji = pillar["ganji"]
    out = [f"대운 {ganji}{_jp(ganji[-1], '은는')} {GROUP_DESC[cgroup]} {ROLE.get(cgod, cgroup)}의 10년이에요."]
    start, end = cycle.get("start_year"), cycle.get("end_year")
    if isinstance(start, int) and 0 <= year - start < 10:
        out.append(f"올해는 그 {ORDINAL[year - start]} 번째 해예요." if year != start else
                   "올해는 대운이 바뀌는 첫해라 생활의 틀을 새로 잡는 해예요.")
        if isinstance(end, int) and year == end and year != start:
            out.append("대운의 마지막 해라 10년의 일을 매듭짓는 때예요.")
    if not ygroup:
        return None, out
    kind = _link(ygroup, cgroup)
    if kind == "year_controls" and year_god == "eating_god" and cgod == "seven_killings":
        out.append("올해 식신이 대운의 편관을 다스리는 식신제살(食神制殺)이에요.")
    else:
        first, _ = LINK[kind]
        out.append(first.format(Y=ygroup, C=cgroup, Yj=_jp(ygroup, "이가"), Cj=_jp(cgroup, "이가"),
                                Yj2=_jp(ygroup, "을를"), Cj2=_jp(cgroup, "을를")))
    out.append(LINK[kind][1])
    cs, cb = pillar.get("stem"), pillar.get("branch")
    if (cs and frozenset((cs, year_stem)) in STEM_CLASH) or (cb and frozenset((cb, year_branch)) in BRANCH_CLASH):
        out.append("대운과 올해 글자가 부딪혀 흐름이 출렁이기 쉬워요.")
    return kind, out


def _jp(word: str, pair: str) -> str:
    return _j(word, pair)[len(word):]


# ---------------------------------------------------------------------------
# 분야별로 더하는 원국 근거 (11/8 정오님: 분야마다 3~5문장)
# ---------------------------------------------------------------------------
from app.engine.services.element_balance import CONTROLLED_BY, CONTROLS, GENERATED_BY, GENERATES  # noqa: E402

AREA_STAR = {"wealth": "재성", "work": "관성", "study": "인성"}
STAR_STATE = {
    "재성": dict(
        none="타고나길 돈은 규칙을 정해 관리할수록 남아요⟦원국에 재성이 드러나 있지 않아요⟧.",
        few="타고나길 큰돈보다 꾸준히 쌓는 방식이 맞아요⟦원국의 재성이 가벼워요⟧.",
        normal="타고나길 벌고 쓰는 균형을 잘 잡는 편이에요⟦원국에 재성이 고르게 있어요⟧.",
        many="타고나길 기회가 많이 보이는 만큼, 고르는 기준이 중요해요⟦원국에 재성이 많아요⟧."),
    "관성": dict(
        none="원래 스스로 정한 규칙이 있어야 일이 잡혀요⟦원국에 관성이 드러나 있지 않아요⟧.",
        few="원래 책임을 하나씩 늘려 가는 방식이 맞아요⟦원국의 관성이 가벼워요⟧.",
        normal="원래 조직의 틀 안에서 힘을 잘 내요⟦원국에 관성이 고르게 있어요⟧.",
        many="원래 책임을 다 끌어안는 편이라 덜어 내야 해요⟦원국에 관성이 많아요⟧."),
    "인성": dict(
        none="배울 때는 직접 해 보며 익히는 방식이 맞아요⟦원국에 인성이 드러나 있지 않아요⟧.",
        few="배울 때는 짧게 자주 보는 방식이 오래가요⟦원국의 인성이 가벼워요⟧.",
        normal="배울 때는 들은 것을 내 것으로 잘 소화해요⟦원국에 인성이 고르게 있어요⟧.",
        many="배우기만 하기보다 꺼내 쓰는 연습이 필요해요⟦원국에 인성이 많아요⟧."),
}
LOVE_SEAT = {
    "비겁": "본래 대등하게 마주 서는 관계가 편해요⟦배우자 자리(일지)에 비겁이 있어요⟧.",
    "식상": "본래 표현하고 챙기면서 마음을 전해요⟦배우자 자리(일지)에 식상이 있어요⟧.",
    "재성": "본래 생활을 함께 꾸리는 관계에서 안정돼요⟦배우자 자리(일지)에 재성이 있어요⟧.",
    "관성": "본래 약속과 책임을 지키는 관계를 중히 여겨요⟦배우자 자리(일지)에 관성이 있어요⟧.",
    "인성": "본래 서로 기대고 돌보는 관계에서 편안해져요⟦배우자 자리(일지)에 인성이 있어요⟧.",
}
HEALTH_STRENGTH = {
    "strong": "타고난 기운이 센 편이라 몸을 움직여야 오히려 가벼워져요⟦일간의 힘이 강해요⟧.",
    "weak": "타고난 기운이 가벼운 편이라 쉬는 시간을 먼저 챙겨야 오래가요⟦일간의 힘이 약한 편이에요⟧.",
    "even": "기운이 한쪽으로 쏠리지 않아 생활 리듬을 지키는 것이 먼저예요.",
}
YEAR_STAR = {
    "wealth": ("재성", "올해는 돈이 들고 나는 폭이 넓어져요⟦올해 재성이 들어와요⟧."),
    "work": ("관성", "올해는 맡은 일의 무게가 커져요⟦올해 관성이 들어와요⟧."),
    "study": ("인성", "올해는 배우고 싶은 마음이 커져요⟦올해 인성이 들어와요⟧."),
}
# 12/23 문장 연결: 타고난 성향 문장 바로 뒤에 올해·10년 문장이 올 때만 붙인다(annual._extend_areas 가 자리를 보고 뗀다).
# 성향이 이미 그쪽으로 기울어 있으면 '게다가', 결이 다르면 '그런데', 배움처럼 반가운 변화면 '마침'.
YEAR_LINK = {"wealth": {"many": "게다가 "}, "work": {"many": "게다가 "}, "study": {"many": "그런데 "}}
YEAR_LINK_DEFAULT = {"wealth": "그런데 ", "work": "그런데 ", "study": "마침 "}
CYCLE_LINK = "게다가 "
CYCLE_AREA = {"비겁": "wealth", "식상": "health", "재성": "wealth", "관성": "work", "인성": "study"}
AREA_KO = {"wealth": "재물", "love": "애정", "work": "일", "health": "건강", "study": "학업"}


def element_group(element: str, day_element: str) -> str:
    if element == day_element:
        return "비겁"
    if GENERATES[day_element] == element:
        return "식상"
    if CONTROLS[day_element] == element:
        return "재성"
    if CONTROLLED_BY[day_element] == element:
        return "관성"
    return "인성"


def _star_state(share: float) -> str:
    if share <= 0:
        return "none"
    if share < 12:
        return "few"
    if share >= 30:
        return "many"
    return "normal"


def natal_area_sentences(composition: dict, day_element: str, day_branch: str | None, strength: str) -> dict:
    """분야마다 원국 근거 한 문장. composition = 오행별 비율(%)."""
    shares = {g: 0.0 for g in GROUP_ORDER}
    for el, v in composition.items():
        shares[element_group(el, day_element)] += v or 0
    out = {area: STAR_STATE[star][_star_state(shares[star])] for area, star in AREA_STAR.items()}
    if day_branch:
        out["love"] = LOVE_SEAT[element_group(ZHI_WUXING[day_branch], day_element)]
    side = "strong" if strength in {"strong", "extremely_strong"} else "weak" if strength in {"weak", "extremely_weak"} else "even"
    out["health"] = HEALTH_STRENGTH[side]
    return out


def cycle_area_sentence(cycle: dict | None) -> tuple[str | None, str | None]:
    if not cycle or not (cycle.get("pillar") or {}).get("ganji"):
        return None, None
    group = GOD_GROUP.get(cycle.get("ten_god") or "")
    if not group:
        return None, None
    ganji = cycle["pillar"]["ganji"]
    return CYCLE_AREA[group], f"10년 단위로 봐도 이 분야의 비중이 커요⟦대운 {ganji}의 {group} 기운이 이 분야로 이어져요⟧."


# ---------------------------------------------------------------------------
# 조립: 분야에 더할 문장 + 맨 아래 '이 풀이의 근거' 상자
# ---------------------------------------------------------------------------
def compose_basis(*, year: int, year_stem: str, year_branch: str, natal: dict[str, str], day_stem: str,
                  balance: dict, strength: str, cycle: dict | None, year_god: str | None) -> dict:
    touches = natal_touch(year_stem, year_branch, natal, day_stem)
    day_el = GAN_WUXING[day_stem]
    area_extra = {k: [v] for k, v in natal_area_sentences(balance.get("composition") or {}, day_el,
                                                          natal.get("day"), strength).items()}
    year_groups = {element_group(GAN_WUXING[year_stem], day_el), element_group(ZHI_WUXING[year_branch], day_el)}
    for area, (star, line) in YEAR_STAR.items():
        if star in year_groups:
            state = next((k for k, v in STAR_STATE[star].items() if v == area_extra[area][0]), None)
            area_extra[area].append(YEAR_LINK[area].get(state, YEAR_LINK_DEFAULT[area]) + line)
    natal_lines = []
    for t in touches:
        fact = touch_fact(t, year_stem, year_branch, day_stem)
        area = POS_AREA.get(t.get("pos"))
        if area:
            area_extra[area].append(touch_attitude(t))
            told = any(x.startswith("이 관계는") for x in natal_lines)      # 두 번째부터는 끝말을 바꾼다
            natal_lines += [fact, f"이 관계는 {AREA_KO[area]} 풀이에 {'담았어요' if told else '반영했어요'}."]
        else:
            natal_lines += [fact, touch_attitude(t)]
    if not touches:
        natal_lines = list(NO_TOUCH)
    c_area, c_line = cycle_area_sentence(cycle)
    if c_area:
        area_extra[c_area].append(CYCLE_LINK + c_line)
    b_kind, b_sent = balance_sentences(year_stem, year_branch, balance, strength)
    c_kind, c_sent = cycle_sentences(cycle, year, year_god, year_stem, year_branch)
    if c_area and c_sent:
        c_sent = c_sent + [f"대운의 흐름은 {AREA_KO[c_area]} 풀이에 더했어요."]
    items = [dict(key="natal", label=f"올해 {year_stem}{year_branch}{_jp(year_branch, '과와')} 내 사주", sentences=natal_lines,
                  kinds=[t["kind"] + (":" + t["pos"] if t.get("pos") else "") for t in touches]),
             dict(key="balance", label="보완 기운", sentences=b_sent, kinds=[b_kind])]
    if c_sent:
        items.append(dict(key="cycle", label="대운", sentences=c_sent, kinds=[c_kind or "none"]))
    return dict(version=TOUCH_VERSION, ganji=year_stem + year_branch, items=items, area_extra=area_extra)


def basis_sentence_list(basis: dict | None) -> list[str]:
    if not basis:
        return []
    return [s for it in basis["items"] for s in it["sentences"]]
