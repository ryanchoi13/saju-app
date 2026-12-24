"""평생운세 '재물'·'애정'과 재물운·애정운이 한 사람에게 반대로 말하지 않는가 (2026-12-24 정오님).

고치기 전에는 무작위 1,000명 중 약 40%가 어긋났다. 규칙이 아니라 화면에 나가는 글을 직접 비교한다.
MONEY_LOVE_N=1000 으로 사람 수를 늘려 돌릴 수 있다.
"""
import os
import random
import re
from collections import Counter
from datetime import date, time

import pytest

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import build_lifetime_overall_report, love_copy
from app.engine.services import lifetime_v3_copy as life_copy
from app.engine.services import love_sections, wealth_sections
from app.engine.services.annual_copy import find_banned
from app.engine.services.lifetime import LIFETIME_NARRATIVE_VERSION
from app.engine.services.love import build_lifetime_love_report
from app.engine.services.wealth import build_lifetime_wealth_report

N = int(os.getenv("MONEY_LOVE_N", "150"))

# (이름, 왼쪽 말, 오른쪽 말). 왼쪽과 오른쪽이 한 사람에게 함께 나오면 어긋난 것.
SWING = ("크게 들어오고 크게 나가는", "한 번에 크게 들어오고")
OPEN = ("숨기지 못하고 환하게", "돌려 말하기보다 진심을 그대로", "마음을 솔직하게 말하는 편")
TALK = ("말로 온기를 전하는 사람",)
CLOSED = ("말로는 아껴요", "마음을 표현하지 않고 기다려요", "겉으로 잘 드러내지 않는 편", "생각하고 받아들이는 힘이 큰 편",
          "다만 내 마음은 쉽게 다 보여 주지")
MONEY = (
    ("평탄 / 크게 오감", ("흐름이 평탄한 편",), SWING),
    ("평탄 / 사람을 통해 나감", ("흐름이 평탄한 편",), ("사람을 통해 돈이 나가는 일이 잦아요", "기회가 자주 보이는 사주")),
    ("큰 기복 없음 / 크게 오감", ("큰 기복 없이",), SWING),
    ("돈 관리를 맡겨라 / 내가 끝까지", ("돈 관리는 믿을 만한 사람이나",), ("내가 끝까지 관리",)),
    ("사람을 따라 나감 / 얽힐 일 없음", ("사람을 따라 나가요", "사람을 통해 나가는 돈"), ("얽힐 일이 많지 않은",)),
)
LOVE = (
    ("드러냄 / 아낌", OPEN, CLOSED),
    ("말로 온기 / 아낌", TALK, CLOSED + ("평소에는 말을 아끼다가", "화려한 말보다")),
    ("먼저 다가감 / 아낌", ("호감을 먼저 주",), CLOSED),
    ("끄는 매력 / 매력 없음", ("먼저 다가오는 사람이 있어요", "호감을 먼저 주", "상대를 끌어당기는 힘"), ("첫눈에 시선을 끌기보다",)),
)


def _people(n=N, seed=11):
    r = random.Random(seed)
    for _ in range(n):
        birth = date.fromordinal(date(1950, 1, 1).toordinal() + r.randrange(21000))
        clock = None if r.random() < .1 else time(r.randrange(24), 30)
        yield birth, clock, calculate_myeongri_core(
            BirthInput(name="정오", gender=r.choice(["male", "female"]), birth_date=birth, birth_time=clock,
                       time_unknown=clock is None), target_date=date(2026, 12, 24))


def _plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def texts(core):
    report = build_lifetime_overall_report(core, "정오")
    assert report["narrative_version"] == LIFETIME_NARRATIVE_VERSION      # 금지어에 걸려 옛 글로 되돌아가지 않았는지
    part = lambda key: _plain(re.search(rf'data-domain="{key}">.*?</article>', report["content"], re.S)[0])
    return (part("money") + _plain(build_lifetime_wealth_report(core, "정오", is_unlocked=True)["content"]),
            part("love") + _plain(build_lifetime_love_report(core, "정오", is_unlocked=True)["content"]))


def conflicts(core) -> tuple[list[str], str]:
    money, love = texts(core)
    out = [name for text, pairs in ((money, MONEY), (love, LOVE)) for name, left, right in pairs
           if any(w in text for w in left) and any(w in text for w in right)]
    return out, love


def test_money_and_love_readings_do_not_contradict():
    found, leads = [], Counter()
    for birth, clock, core in _people():
        bad, love = conflicts(core)
        found += [(str(birth), str(clock), b) for b in bad]
        shown = [g for g, h in love_copy.HEADLINES.items() if h in love]
        assert len(shown) == 1, shown
        leads[shown[0]] += 1
    print(Counter(f[2] for f in found), len({f[:2] for f in found}), leads)
    assert found == []
    for group in ("trust", "reality", "independence", "expression", "care"):     # 예전에는 뒤의 두 유형이 나오지 않았다
        assert leads[group] / N > (.08 if N >= 1000 else 0), leads      # 적은 인원에서는 비율이 크게 흔들린다


def test_compared_phrases_still_exist():
    """문장을 고쳐서 비교할 말이 사라지면 위 점검이 헛돈다."""
    bank = " ".join(str(v) for m in (life_copy, love_sections, love_copy, wealth_sections) for k, v in vars(m).items()
                    if k.isupper())
    for _, left, right in MONEY + LOVE:
        for group in (left, right):
            assert any(w in bank for w in group) or group == ("호감을 먼저 주",), group


NEW = ([s for k in ("swing", "share") for s in life_copy.MONEY[k]] + list(life_copy.LOVE_CHARM.values())
       + [wealth_sections.VESSEL_EVEN_SWING[1], wealth_sections.PEOPLE_ALONE_NONE, love_sections.WEAK_WORDS_CLOSED,
          love_sections.PALACE_HIDDEN_TALK, *love_sections.WEAK_TALK.values(), *love_sections.STEM_LOVE_CLOSED.values(),
          *love_sections.STEM_LOVE_TALK.values()])


@pytest.mark.parametrize("text", NEW)
def test_new_sentences_pass_the_word_rules(text):
    assert find_banned(text) == [] and love_copy.find_flagged(text) == []
