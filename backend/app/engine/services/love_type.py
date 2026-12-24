"""연애 기질 한 곳에서 정하기 (2026-12-24 정오님).

- lead  십성 열 개를 모두 센다. 예전에는 여섯 개만 세어 식상·인성 유형이 한 명도 나오지 않았다.
        인연의 별(남 재성·여 관성) 규칙은 love_depth 에 그대로 있다.
- open/closed  마음을 드러내는 면과 아끼는 면. 둘이 함께 있으면 두 면을 이어 주는 문장을 쓴다.
"""
from __future__ import annotations

from app.engine.core.models import MyeongriCoreResult
from app.engine.services import love_copy, love_depth
from app.engine.services import love_sections as sec
from app.engine.services.theme_core import PEACH, hidden_tally, natal_counts, tally


def love_type(core: MyeongriCoreResult) -> dict:
    counts = tally(core)
    lead = love_copy.lead_group(counts, hidden_tally(core))
    gender = "female" if str(getattr(core.input, "gender", "")) == "female" else "male"
    weak = love_depth.weak_points(core, gender, core.synthesis.strength_state, natal_counts(core), {"periods": []})
    day = core.natal_facts.pillars["day"]
    shy = bool({"hidden", "think"} & set(weak)) or \
        love_depth._god(day.stem, love_depth._main(day.branch)) == "indirect_resource"
    return dict(counts=counts, lead=lead, shy=shy, closed=shy or lead in ("reality", "care"))


def stem_love(kind: dict, stem: str) -> str:
    if kind["closed"] and stem in sec.STEM_LOVE_CLOSED:
        return sec.STEM_LOVE_CLOSED[stem]
    if kind["lead"] == "expression" and stem in sec.STEM_LOVE_TALK:
        return sec.STEM_LOVE_TALK[stem]
    return sec.STEM_LOVE.get(stem, "")


def weak_body(kind: dict, key: str) -> str:
    if kind["lead"] == "expression" and key in sec.WEAK_TALK:
        return sec.WEAK_TALK[key]
    if key == "words" and kind["closed"] and kind["lead"] != "expression":
        return sec.WEAK_WORDS_CLOSED
    return sec.WEAK[key][1]


def palace_text(kind: dict, god: str) -> str:
    if god == "indirect_resource" and kind["lead"] == "expression":
        return sec.PALACE_HIDDEN_TALK
    return sec.PALACE_GOD[god]


def charm_facts(core: MyeongriCoreResult) -> dict:
    """원국 도화(연지·일지 삼합의 욕지)와 홍염(일간 기준). 평생운세와 애정운이 같이 쓴다."""
    p = core.natal_facts.pillars
    have = {k: p[k].branch for k in sec.PILLAR_ORDER if p.get(k) is not None}
    targets = {k: PEACH[have[k]] for k in ("year", "day") if k in have}
    positions = sorted({pos for t in targets.values() for pos, b in have.items() if b == t}, key=sec.PILLAR_ORDER.index)
    red = [pos for pos, b in have.items() if b == sec.REDFLOWER_STEM[p["day"].stem]]
    return dict(targets=targets, positions=positions, red=red)
