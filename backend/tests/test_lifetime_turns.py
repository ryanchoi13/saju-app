"""평생운세 6 '앞으로 눈여겨볼 해'(12/24, 12/27): 고르는 기준과 문장."""
import random
import re
from datetime import date, time

import pytest

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import build_lifetime_overall_report
from app.engine.services import lifetime_turns as turns
from app.engine.services.lifetime import LIFETIME_NARRATIVE_VERSION
from app.engine.services.lifetime_v3 import check_paragraph

BANKS = {"watch": turns.WATCH, "watch_young": turns.WATCH_YOUNG, "favor": turns.GOOD_FAVOR,
         "favor_young": turns.GOOD_FAVOR_YOUNG, "fill": turns.GOOD_FILL, "bond": turns.GOOD_BOND}
PARAGRAPHS = [(f"{b}.{k}", v) for b, bank in BANKS.items() for k, v in bank.items()]


def _report(birth, clock, gender):
    core = calculate_myeongri_core(BirthInput(name="정오", gender=gender, birth_date=birth, birth_time=clock,
                                              time_unknown=clock is None), target_date=date.today())
    return build_lifetime_overall_report(core, "정오")


@pytest.mark.parametrize("key,lines", PARAGRAPHS)
def test_every_sentence_passes_the_reading_rules(key, lines):
    """한 문장이라도 금기어에 걸리면 풀이 전체가 옛 버전으로 되돌아간다."""
    assert check_paragraph(" ".join(lines)) == [], key
    ends = [s.rstrip(".").split()[-1] for s in lines]
    assert len(set(ends)) == 3, (key, ends)
    assert lines[0].endswith("쉬워요."), key               # 단정하지 않는다
    assert not re.search(r"\d+월", " ".join(lines)), key


def test_same_bar_for_both_tones_and_no_mixed_good_years():
    rng, seen, scopes = random.Random(1224), {"watch": 0, "good": 0}, set()
    for _ in range(120):
        birth = date.fromordinal(date(1945, 1, 1).toordinal() + rng.randrange(27000))
        report = _report(birth, None if rng.random() < .15 else time(rng.randrange(24), 30), rng.choice(("male", "female")))
        assert report["narrative_version"] == LIFETIME_NARRATIVE_VERSION, birth     # 조립이 실패하지 않는다
        meta = report["evidence_summary"]["v3"]["turns"]
        if not meta:
            continue
        years = meta["years"]
        section = report["content"].split('data-lifetime-section="turns"')[1].split("</section>")[0]
        assert "다음 대운" not in section and "시작돼요" not in section
        scopes.add(meta["scope"])
        end = meta["last_year"] if meta["scope"] != "near" else date.today().year + turns.MIN_SPAN
        assert all(y["year"] <= end for y in years), birth          # 지금 대운(또는 앞으로 5년) 안의 해만
        assert len(years) <= turns.LIMIT and len({y["reason"] for y in years}) == len(years)
        assert [y["year"] for y in years] == sorted(y["year"] for y in years)
        for y in years:
            assert y["year"] > date.today().year and y["score"] >= turns.THRESHOLD
            seen[y["tone"]] += 1
    assert min(seen.values()) > 30 and {"current", "near"} <= scopes


def test_known_chart():
    """1978-03-13 사시 남성: 지금 대운(2034년까지)에서 2029·2030년이 걸린다."""
    natal = {"year": "午", "month": "卯", "day": "戌", "hour": "巳"}
    elements = {e: {"state": s} for e, s in zip("木火土金水", ("many", "many", "some", "none", "none"))}
    profile = {"elements": elements, "strength": "strong"}
    assert turns.rate_year(2029, "申", natal, "甲", profile)["reason"] == "clash:month"
    assert turns.rate_year(2030, "申", natal, "甲", profile)["reason"] == "stem_clash"
