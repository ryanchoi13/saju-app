"""'피할 것' 이름표에는 피할 일만 온다(12/24). '~해 보세요' 같은 권하는 문장이 섞이면 이름표와 어긋난다."""
import re

from app.engine.services import daily_rx, daily_shinsal

# 하지 않기·미루기·줄이기·멈추기 가운데 하나는 있어야 한다
AVOID = re.compile(r"않|말아|말고|말기|말자|거절하진|진 말|미루|미뤄|피하|넘기면|넘겨|삼키|삼켜|비켜|줄이|내려놓|흘려들|넘어가|일찍 들어오|밀려요|늦지 않")


def test_every_dont_sentence_names_something_to_avoid():
    rows = [(f"{e}[{i}]", t) for e, d in daily_rx.BANK.items() for i, (_, _, t) in enumerate(d["dont"])]
    rows += [(f"{n}/{tone}[{i}]", t) for n, tones in daily_shinsal.RX.items() for tone, b in tones.items()
             for i, t in enumerate(b["dont"])]
    assert len(rows) == 229
    assert [r for r in rows if not AVOID.search(r[1])] == []
