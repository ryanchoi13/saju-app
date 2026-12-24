"""일하는 유형 한 곳에서 정하기 (2026-12-24 정오님).

평생운세 '일' · 직업운 · 사업운이 저마다 다른 규칙으로 유형을 정해, 무작위 1,000명 중 43%가 서로 어긋나는 말을 들었다.
이제 셋 다 여기 결과를 쓴다. 풀이 사이가 다시 어긋나는지는 tests/test_work_consistency.py 가 본다.

- lead     가장 두드러진 십성 줄기. 여덟 글자 십성 열 개를 모두 세고, 같으면 지장간으로 가른다.
- fit      사업형·직장형·전문가형·나중 독립형(venture_sections.fit_type). 돈 버는 방식(money)도 이것에서 나온다.
- place    힘이 나는 자리. 관성 개수로 정하되 fit·lead 와 반대로 갈 때는 가운데(neutral)로 둔다.
"""
from __future__ import annotations

from app.engine.core.models import MyeongriCoreResult
from app.engine.services import career_copy
from app.engine.services.now_me import hour_confidence
from app.engine.services.theme_core import hidden_tally, tally
from app.engine.services.venture_sections import fit_type

MONEY_OF_FIT = {"venture": "venture", "salary": "salary", "later": "salary", "pro": "piece"}
LEAD_KO = {"officer": "관성", "output": "식상", "wealth": "재성", "peers": "비겁", "resource": "인성"}


def group_total(counts: dict, group: str) -> int:
    return sum(n for god, n in counts.items() if career_copy.GROUP_OF_TEN_GOD.get(god) == group)


def work_type(core: MyeongriCoreResult) -> dict:
    counts = tally(core)
    lead = career_copy.lead_group(counts, hidden_tally(core))
    state = str(core.synthesis.strength_state or "")
    strength = career_copy.strength_key(state) if career_copy.strength_decided(state) else None
    fit, rule, clear = fit_type(counts, strength)
    officer = group_total(counts, "officer")
    if officer >= 2 and fit in ("salary", "later") and lead not in ("output", "peers"):
        place = "organized"
    elif officer == 0 and fit != "salary" and hour_confidence(core) == "high":
        place = "autonomous"
    else:
        place = "neutral"
    return dict(counts=counts, lead=lead, strength=strength, fit=fit, fit_rule=rule, fit_clear=clear,
                money=MONEY_OF_FIT[fit], place=place, wealth=group_total(counts, "wealth"), officer=officer)


def bridge_key(lead: str, money: str) -> str | None:
    """맞는 일터와 돈 버는 방식이 서로 다른 쪽을 볼 때 둘을 이어 주는 문장의 키."""
    if lead in ("officer", "resource") and money in ("venture", "piece"):
        return "steady_place"
    if lead == "peers" and money == "salary":
        return "free_hand"
    return None
