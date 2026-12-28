"""화면 문단 말투(2026-12-23, 말랑이 14·15번): 한 문단에 같은 끝말은 한 번, 총운이 한 말을 분야가 되풀이하지 않는다."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "scripts")) if p not in sys.path]
import check_reading_screens as screens                                      # noqa: E402

from app.engine.services import annual, annual_touch, annual_v2, daily_story as S   # noqa: E402


def _share(paras):
    return sum(bool(screens.dup(p)) for _, p in paras) / len(paras)


def test_daily_paragraphs_do_not_repeat_an_ending():
    assert _share(screens.daily(12, 3)) <= 0.01      # 정오님이 고른 장면 하나는 원래 '있어요'가 두 번


def test_report_paragraphs_do_not_repeat_an_ending():
    assert _share(screens.reports(["business", "venture", "love", "health", "wealth", "study", "family"], 3)) == 0
    assert _share(screens.reports(["daewoon"], 10)) == 0
    assert _share(screens.reports(["sinnian"], 8, 2027)) <= 0.005


def test_pairs_catch_an_echo_but_not_common_words():
    assert S._pairs("곁에 있는 사람이 든든해요.") & S._pairs("특히 곁에 있는 사람과는 마음이 맞아요.")
    assert not S._pairs("가까운 사람과 부딪혀요.") & S._pairs("가까운 사람에게 안부를 전해요.")


def test_no_orphan_link():
    assert annual_v2._no_orphan(["그러니 저녁은 가볍게 드세요.", "그러니 자요."]) == ["저녁은 가볍게 드세요.", "그러니 자요."]
    year = "그런데 " + annual_touch.YEAR_STAR["wealth"][1]
    assert annual._fit_link(year, [], []).startswith("올해는")
    assert annual._fit_link(year, ["타고나길 …"], []) == year
    assert annual._fit_link("그러니 먼저 꺼내도 돼요.", [], ["그러니 쉬어요."]) == "먼저 꺼내도 돼요."


def test_annual_areas_never_start_with_a_link():
    for _, p in screens.reports(["sinnian"], 6, 2027):
        assert not re.match("그러니 |그럴 땐 |그럴수록 |게다가 ", p[0]), p
