"""메뉴 '그날 상태' 1차 (2026-12-22, 정오님 + 말랑이 공부 dalha-research outbox/2026-12-22-06·07·10, decisions/2026-12-22-01).

목적: 메뉴를 오행 가점으로만 뿌리지 않고, 그날 기운을 읽어 '이유 있는 쪽'으로 살짝 튼다. 절대 규칙이 아니다.
근거 등급: 명리 고전은 음식을 처방하지 않는다. 아래 번역은 전부 편집 해석이다(화면 문구도 '~한 쪽으로 골랐어요' 제안형만).
- 판정은 하루 하나, 어느 조건에도 안 걸리면 '없음'(지금 엔진 그대로). 원국 경향 × 그날 방아쇠 구조.
- 가점은 작게: 상태 태그 +3, 반대(heavy) −2, 익숙한·새로운 쪽은 +2(정오님 조건 2). 오행 일진(+5/+3)이 주인공.
- 끼니 선호(허용과 따로, 정오님 결정 1번): 메뉴×끼니 −3~+3. 상태 가점과 합쳐 −3~+4로 자른다. 죽 저녁은 엔진 −6 하나만 쓴다.
- 12/29: 점심에 저녁 쪽 메뉴, 저녁에 점심 쪽 메뉴는 기운 만큼 더 깎는다(misfit). 남는 어색한 짝은 daily.py 가 서로 바꾼다.
태그 표: menu_tags_20261222.txt (이름|태그|아침/점심/저녁 선호). 말랑이 v3 + 클로드가 'light'에서 뺀 19개(전·잡채·튀김·떡볶이 등).
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from app.engine.constants import GAN_WUXING

_ROWS = [line.split("|") for line in
         Path(__file__).with_name("menu_tags_20261222.txt").read_text(encoding="utf-8").splitlines() if line]
TAGS = {name: frozenset(t for t in tags.split(",") if t) for name, tags, _ in _ROWS}
_MEAL_INDEX = {"breakfast": 0, "lunch": 1, "dinner": 2}
PREF = {name: tuple(None if v == "·" else int(v) for v in pref.split("/")) for name, _, pref in _ROWS}

# 상태 → (가점 줄 태그, 가점, 감점 줄 태그, 감점)
STATES = {
    "gentle": ("gentle", 3, "heavy", -2),     # 속 편한 쪽
    "warm": ("warm", 3, None, 0),             # 따뜻한 국물 쪽
    "light": ("light", 3, "heavy", -2),       # 가볍게
    "hearty": ("hearty", 3, None, 0),         # 든든한 한 끼
    "familiar": ("familiar", 2, None, 0),     # 집밥 같은 쪽
    "new": ("new", 2, None, 0),               # 평소와 다른 요리권
}
LABELS = {"gentle": "부담 없는 쪽", "warm": "따뜻한 국물 쪽", "light": "가볍게 먹는 쪽", "hearty": "든든한 한 끼 쪽",
          "familiar": "집밥 같은 쪽", "new": "평소와 다른 쪽"}
CAP = (-3, 4)
_GOOD = ("좋음", "아주 좋음")
_LOW = ("나쁨", "주의")
_TENSION = {"branch_clash", "branch_punishment"}
_UNION = {"branch_six_combination", "branch_three_combination"}
_YANG = set("甲丙戊庚壬")
_GEN = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}


def _ten_god_kind(day_master: str, stem: str) -> str:
    """그날 천간이 일간에게 무엇인지(필요한 것만): 상관 / 식신 / 인성 / 그 밖."""
    dm, el = GAN_WUXING[day_master], GAN_WUXING[stem]
    same = (day_master in _YANG) == (stem in _YANG)
    if _GEN[dm] == el:
        return "식신" if same else "상관"
    if _GEN[el] == dm:
        return "인성"
    return ""


def decide(core, ganji: str, day: date, climate_tags: frozenset[str]) -> str | None:
    """그날 상태 하나(없으면 None). climate_tags 는 원국 조후 경향(warm/cool), 고정값이라 방아쇠와 함께만 쓴다."""
    from app.engine.services import daily_score
    ev = daily_score.evaluate(core, ganji, day)
    grade, conf = ev["grade"], ev["confidence"]
    rels = daily_score.daily_relationships(core, ganji, day)

    def hits(types, pillars):
        return any(r["type"] in types and any(m["pillar"] in pillars for m in r["members"]) for r in rels)

    branch, month = ganji[1], day.month
    # 1 속 편한: 일지와 충·형이 걸리고 그날 등급이 주의 이하(월지까지 넣으면 넷 중 하루꼴로 너무 잦다)
    if grade in _LOW and hits(_TENSION, {"day"}):
        return "gentle"
    # 2 따뜻하게: 원국이 따뜻하게 쪽 + 겨울 일지 + 실제로 추운 달(정오님·말랑이: 조후는 월령 기반이라 실제 계절과 함께)
    if "warm" in climate_tags and branch in "亥子丑" and month in (11, 12, 1, 2):
        return "warm"
    # 3 가볍게: 원국이 시원하게 쪽 + 여름 일지 + 더운 달, 나쁜 날은 빼고
    if "cool" in climate_tags and branch in "巳午未" and month in (6, 7, 8) and grade != "나쁨":
        return "light"
    # 4 든든한: 좋은 날 + 육합·삼합, 신호가 약한 날은 빼고
    if grade in _GOOD and conf != "약" and hits(_UNION, {"day"}):
        return "hearty"
    kind = _ten_god_kind(core.natal_facts.pillars["day"].stem, ganji[0])
    # 5 익숙한: 인성일 + 보통 날
    if kind == "인성" and grade == "보통":
        return "familiar"
    # 6 새로운 쪽: 상관일만(식신은 온화·안정 쪽이라 뺀다) + 좋은 날, 약한 신호 빼고
    if kind == "상관" and grade in _GOOD and conf != "약":
        return "new"
    return None


# 12/29 정오님: 점심다운 메뉴·저녁다운 메뉴에 가중치를 확실히. 12/22 값은 오행(+5/+3)과 날짜 흔들기에 묻혀 점심 치킨이 나왔다.
# 어울리는 끼니를 더 밀면 치킨·닭갈비로 쏠리므로, 어울리지 않는 끼니에서 기울기(dinner_lean)만큼 더 깎는다.
MISFIT_WEIGHT = 1


def meal_pref(name: str, period: str) -> int:
    """메뉴×끼니 선호(−3~+3). 표에 없거나 그 끼니에 안 내는 메뉴는 0."""
    pref = PREF.get(name)
    value = pref[_MEAL_INDEX[period]] if pref and period in _MEAL_INDEX else None
    return value or 0


def dinner_lean(name: str) -> int:
    """양수면 저녁 쪽, 음수면 점심 쪽 메뉴."""
    return meal_pref(name, "dinner") - meal_pref(name, "lunch")


def misfit(name: str, period: str) -> int:
    """점심에 저녁 쪽 메뉴, 저녁에 점심 쪽 메뉴면 기운 만큼(0 이상)."""
    if period not in ("lunch", "dinner"):
        return 0
    return max(0, dinner_lean(name) if period == "lunch" else -dinner_lean(name))


def bonus(name: str, period: str, state: str | None) -> int:
    """상태 가점 + 끼니 선호(합은 CAP 안) − 어울리지 않는 끼니 감점(CAP 밖)."""
    value = 0
    if state:
        good, plus, bad, minus = STATES[state]
        tags = TAGS.get(name, frozenset())
        value += plus if good in tags else 0
        value += minus if bad and bad in tags else 0
    if period == "dinner" and name.endswith("죽"):   # 죽 저녁은 daily_menu 의 −6 하나만
        return max(CAP[0], min(CAP[1], value))
    value += meal_pref(name, period)
    return max(CAP[0], min(CAP[1], value)) - MISFIT_WEIGHT * misfit(name, period)
