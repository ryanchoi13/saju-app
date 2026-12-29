"""올해운세 '부동산·큰 계약' 칸 (2026-12-29): 재물운과 어긋나지 않는지, 다섯 줄 유지, 성사 예측 없음."""
import datetime as dt
import random
import re
import unittest

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import annual_contract as ac
from app.engine.services.annual import build_annual_overall_report
from app.engine.services.annual_v2 import validate_month, validate_year
from app.engine.services.wealth import build_lifetime_wealth_report

TODAY = dt.date(2026, 12, 29)


def _core(d=dt.date(1978, 3, 13), t=dt.time(11, 0), g="male"):
    return calculate_myeongri_core(BirthInput(name="t", gender=g, birth_date=d, birth_time=t, time_unknown=False), target_date=TODAY)


def _people(n, seed=1229):
    r = random.Random(seed)
    for _ in range(n):
        yield _core(dt.date(1955, 1, 1) + dt.timedelta(days=r.randrange(18500)), dt.time(r.randrange(24), 30), r.choice(["male", "female"]))


class AnnualContractTests(unittest.TestCase):
    def test_known_person(self):
        core = _core()
        self.assertEqual((ac.year_kind(core, 2026), ac.year_kind(core, 2027)), ("show", "deal"))
        c = build_annual_overall_report(core, "정오", 2027)["content"]
        self.assertIn('data-annual-extra="contract"', c)
        self.assertIn("거래 이야기는 8월", c)
        self.assertNotIn("⟦", c)

    def test_people_pass_rules(self):
        for core in _people(40):
            for year in (2026, 2027):
                r = build_annual_overall_report(core, "정오", year)["reading"]
                self.assertEqual(validate_year(r), [])
                self.assertEqual(r["extras"][0]["key"], "contract")

    def test_months_replace_wealth_line_only(self):
        lines = {t for v in ac.MONTH.values() for t in v.values()}
        for core in _people(20, 7):
            months = build_annual_overall_report(core, "정오", 2027)["evidence_summary"]["months"]
            hits = 0
            for m in months:
                r = m["reading"]
                self.assertEqual(validate_month(r), [])
                wealth = [x["text"] for x in r["lines"] if x["area"] == "wealth"]
                self.assertEqual(len(wealth), 1)
                self.assertFalse([x for x in r["lines"] if x["area"] != "wealth" and x["text"] in lines])
                hits += wealth[0] in lines
            self.assertTrue(1 <= hits <= 3)

    def test_agrees_with_wealth_theme(self):
        for core in _people(40, 9):
            html = build_lifetime_wealth_report(core, "정오", is_unlocked=True)["content"]
            good = re.search(r"큰돈을 움직이기 좋은 해는 ([^<]*?)이에요", html)
            for y in map(int, re.findall(r"(\d{4})년", good.group(1)) if good else ()):
                self.assertEqual(ac.year_kind(core, y), "deal")
                self.assertFalse(ac.year_moves(core, y))

    def test_no_sale_prediction(self):
        texts = [s for v in ac.YEAR.values() for s in v] + [s for v in ac.MONTH.values() for s in v.values()] + [ac.LAND, ac.ROB, ac.MOVE]
        for s in texts:
            self.assertIsNone(re.search(r"팔려요|팔립니다|팔리는 (달|해)|사야|팔아야|오를|이익", s), s)

    def test_minor_has_no_section(self):
        c = build_annual_overall_report(_core(dt.date(2015, 5, 5)), "아이", 2027)["content"]
        self.assertNotIn('data-annual-extra="contract"', c)
        self.assertNotIn("매매나 큰 계약", c)


if __name__ == "__main__":
    unittest.main()
