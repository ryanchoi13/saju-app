"""돈 성향 한 곳에서 정하기 (2026-12-24 정오님).

평생운세 '재물'과 재물운이 따로 정해 "평탄하다"와 "크게 들어오고 크게 나간다"를 함께 말하던 것을 막는다.
다시 어긋나는지는 tests/test_money_love_consistency.py 가 본다.
"""
from __future__ import annotations

from app.engine.core.models import MyeongriCoreResult
from app.engine.services.theme_core import natal_counts


def money_type(core: MyeongriCoreResult) -> dict:
    n = {k: len(v) for k, v in natal_counts(core).items()}
    strength = core.synthesis.strength_state
    weak = strength in ("weak", "extremely_weak")
    strong = strength in ("strong", "extremely_strong")
    d, i = n.get("direct_wealth", 0), n.get("indirect_wealth", 0)
    wealth = d + i
    output = n.get("eating_god", 0) + n.get("hurting_officer", 0)
    peers = n.get("peer", 0) + n.get("rob_wealth", 0)
    if wealth == 0:
        vessel = "none"
    elif wealth >= 3 and weak:
        vessel = "heavy"
    elif peers >= 3:
        vessel = "rival"
    elif output >= 1 and not weak:
        vessel = "output"
    elif strong and wealth <= 1:
        vessel = "strong"
    else:
        vessel = "even"
    style = "none" if not wealth else "both" if d == i else "direct" if d > i else "indirect"
    return dict(vessel=vessel, style=style, wealth=wealth)


def lifetime_neutral_key(kind: dict) -> str:
    """평생운세에서 재물이 도드라지지 않는 사람도 재물운과 같은 쪽을 말하게 한다."""
    if kind["vessel"] == "rival":
        return "share"
    return "swing" if kind["style"] == "indirect" else "neutral"
