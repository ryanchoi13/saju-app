"""평생운세 '일' · 직업운 · 사업운이 한 사람에게 같은 말을 하는가 (2026-12-24 정오님: 어긋나는 것을 모두 찾자).

고치기 전에는 무작위 1,000명 중 43%가 어긋났다. 화면에 나가는 글을 직접 비교한다.
WORK_CONSISTENCY_N=1000 으로 사람 수를 늘려 돌릴 수 있다.
"""
import os
import random
import re
from collections import Counter
from datetime import date, time

import pytest

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import build_lifetime_overall_report
from app.engine.services import business_fit as bf
from app.engine.services import career_copy, career_sections, lifetime_v3_copy, venture_sections
from app.engine.services.annual_copy import find_banned
from app.engine.services.career import build_lifetime_career_report
from app.engine.services.lifetime import LIFETIME_NARRATIVE_VERSION
from app.engine.services.venture import build_venture_report
from app.engine.services.work_type import LEAD_KO, MONEY_OF_FIT, work_type

N = int(os.getenv("WORK_CONSISTENCY_N", "150"))
TODAY = date(2026, 12, 24)


def _people(n=N, seed=7):
    r = random.Random(seed)
    for _ in range(n):
        birth = date.fromordinal(date(1950, 1, 1).toordinal() + r.randrange(21000))
        clock = None if r.random() < .1 else time(r.randrange(24), 30)
        yield birth, clock, calculate_myeongri_core(
            BirthInput(name="정오", gender=r.choice(["male", "female"]), birth_date=birth, birth_time=clock,
                       time_unknown=clock is None), target_date=TODAY)


def _plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def conflicts(core) -> list[str]:
    wt = work_type(core)
    life_report = build_lifetime_overall_report(core, "정오")
    assert life_report["narrative_version"] == LIFETIME_NARRATIVE_VERSION
    life = _plain(re.search(r'data-domain="work">.*?</article>', life_report["content"], re.S)[0])
    career = _plain(build_lifetime_career_report(core, "정오", is_unlocked=True)["content"])
    venture = _plain(build_venture_report(core, "정오", is_unlocked=True)["content"])
    lead, out = wt["lead"], []

    said_life = [g for g, ko in LEAD_KO.items() if lifetime_v3_copy.WORK_GROUP[ko][0] in life]
    said_career = [g for g, h in career_copy.HEADLINES.items() if h in career]
    said_venture = [g for g, (h, _) in venture_sections.NATURE.items() if h in venture]
    if not said_life == said_career == said_venture == [lead]:
        out.append(f"대표 성향 {said_life} {said_career} {said_venture}")
    money = [k for k, t in career_sections.MONEY_TITLE.items() if career_sections.MONEY_TEXT[k] in career]
    fit = [k for k, v in venture_sections.FIT.items() if v[0] in venture]
    if [MONEY_OF_FIT[f] for f in fit] != money:
        out.append(f"돈 버는 방식 {money} / 사업 유형 {fit}")
    if "숫자와 마무리는" in life and (lead == "wealth" or wt["wealth"] >= 2):
        out.append("숫자에 밝은데 숫자를 맡기라 함")
    nature = bf.NATURE_NAME["peer" if lead == "peers" else lead] if lead != "balanced" else None
    if nature and re.search(re.escape(nature) + r"\([^)]*\)은 손에 덜 붙어요", career):
        out.append("잘 맞는 직무 = 덜 붙는 일")
    if nature and re.search(re.escape(nature) + r" · 덜 맞음", venture):
        out.append("사업운에서 대표 성향의 일이 덜 맞음")
    if "지시를 받는 자리보다" in life and "salary" in fit:
        out.append("판을 짜는 자리 / 직장형")
    if "맡은 선이 분명한 자리" in life and ({"venture", "pro"} & set(fit) or lead in ("peers", "output")):
        out.append("선이 분명한 자리 / 스스로 움직이는 유형")
    return out


def test_three_readings_say_the_same_thing():
    found, leads, fits = [], Counter(), Counter()
    for birth, clock, core in _people():
        wt = work_type(core)
        leads[wt["lead"]] += 1
        fits[wt["fit"]] += 1
        found += [(birth, clock, c) for c in conflicts(core)]
    assert found == []
    for group in LEAD_KO:                      # 예전 직업운에서는 비겁·인성 유형이 한 명도 나오지 않았다
        assert leads[group] / N > .08, leads
    assert set(fits) == set(MONEY_OF_FIT)


@pytest.mark.parametrize("text", list(career_sections.MONEY_BRIDGE.values())
                         + [lifetime_v3_copy.WORK_HIDDEN_OFFICER_WEALTH, venture_sections.TIRING_WORD])
def test_new_sentences_pass_the_word_rules(text):
    assert find_banned(text) == []
