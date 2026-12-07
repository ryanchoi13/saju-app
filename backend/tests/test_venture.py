"""사업운 테마 (2026-11-25, 12-08 적합도 칸 추가): 무료 3칸 + 유료 8칸, 220복채, 다른 테마운과 같은 잠금 원칙."""
import datetime
import html
import re
import sys
import unittest
from pathlib import Path

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import venture_sections as sec
from app.engine.services.annual_copy import find_banned
from app.engine.services.venture import build_venture_report

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import report_access  # noqa: E402

PAID = ("kind", "industry", "partner", "capital", "cycle", "years", "open", "actions")


def _core(birth=datetime.date(1978, 3, 13), time=datetime.time(11, 0), gender="male"):
    return calculate_myeongri_core(
        BirthInput(name="t", gender=gender, birth_date=birth, birth_time=time, time_unknown=time is None),
        target_date=datetime.date(2026, 11, 25))


def _text(content: str) -> str:
    content = re.sub(r'<details class="reading-evidence">.*?</details>', "", content, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", content))


class VentureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = _core()
        cls.paid = build_venture_report(cls.core, "최정오", is_unlocked=True)
        cls.free = build_venture_report(cls.core, "최정오")

    def test_bank_has_no_banned_words_or_hedges(self):
        for s in sec.all_sentences():
            self.assertEqual(find_banned(s), [], s)
            self.assertIsNone(re.search(r"수 있어요|수 있습니다|일지도", s), s)

    def test_paid_has_all_sections(self):
        c = self.paid["content"]
        for key in ("fit", "nature", "traps", *PAID):
            self.assertIn(f'data-venture-section="{key}"', c)
        self.assertEqual(len(re.findall(r'data-venture-trap="\d"', c)), 3)
        self.assertEqual(len(re.findall(r'data-venture-year="\d{4}"', c)), 5)
        self.assertEqual(find_banned(_text(c)), [])
        self.assertIsNone(re.search(r"수 있어요|수 있습니다", _text(c)))

    def test_locked_carries_no_paid_body(self):
        c = self.free["content"]
        for key in PAID:
            self.assertNotIn(f'data-venture-section="{key}"', c)
        self.assertNotIn("v1", self.free["evidence_summary"])
        self.assertIn('data-paywall-cta="theme-venture"', c)
        # 문자열 'true' 같은 값으로는 열리지 않는다
        self.assertFalse(build_venture_report(self.core, "t", is_unlocked="true")["is_unlocked"])

    def test_locked_traps_show_one_and_fade_second(self):
        c = self.free["content"]
        traps = [sec.TRAPS[k] for k in self.free["evidence_summary"]["traps"]]
        self.assertIn('data-venture-trap="1"', c)
        self.assertIn(html.escape(traps[0][2]), c)          # 1번은 처방까지
        self.assertIn("data-paywall-fade", c)
        self.assertIn(html.escape(traps[1][0]), c)          # 2번은 제목·설명만 흐리게
        self.assertNotIn(html.escape(traps[1][2]), c)
        self.assertNotIn('data-venture-trap="3"', c)
        self.assertNotIn(html.escape(traps[2][1]), c)        # 3번은 싣지 않는다

    def test_fit_rules(self):
        # 정오님 원국: 재성 중심·신강 → 사업형
        self.assertEqual(self.free["evidence_summary"]["fit"]["type"], "venture")
        self.assertIn('data-venture-section="fit"', self.free["content"])
        self.assertEqual(sec.fit_type({"indirect_wealth": 2}, "weak")[:2], ("later", "jaeda_sinyak"))
        self.assertEqual(sec.fit_type({"eating_god": 1, "direct_wealth": 1}, "balanced")[0], "venture")
        self.assertEqual(sec.fit_type({"direct_officer": 1, "direct_resource": 2}, None)[:2], ("salary", "gwanin_sangsaeng"))
        self.assertEqual(sec.fit_type({"hurting_officer": 2, "peer": 1}, "strong")[0], "pro")
        self.assertFalse(sec.fit_type({}, None)[2])
        # 강약 보류면 강약 규칙은 건너뛴다
        self.assertNotEqual(sec.fit_type({"indirect_wealth": 2}, None)[1], "jaeda_sinyak")

    def test_fit_spread(self):
        # 여러 사람이 한 유형으로만 몰리지 않는지(바넘 방지) 대략 확인
        seen = set()
        for y in range(1960, 2006, 3):
            for mth, hr in ((2, 3), (6, 9), (9, 15), (12, 21)):
                r = build_venture_report(_core(datetime.date(y, mth, 11), datetime.time(hr, 0)), "t")
                seen.add(r["evidence_summary"]["fit"]["type"])
        self.assertGreaterEqual(len(seen), 3, seen)

    def test_repeatable(self):
        self.assertEqual(self.paid["content"], build_venture_report(self.core, "최정오", is_unlocked=True)["content"])

    def test_same_price_and_rules_as_other_themes(self):
        self.assertEqual(report_access.REPORT_PRICES["venture"], report_access.REPORT_PRICES["wealth"])
        self.assertIn("venture", report_access.TIERED_REPORTS)
        self.assertEqual("venture" in report_access.SOON_REPORTS, "wealth" in report_access.SOON_REPORTS)

    def test_other_people_render(self):
        for b, t, g in ((datetime.date(1995, 7, 2), datetime.time(4, 10), "female"),
                        (datetime.date(1988, 12, 24), datetime.time(22, 0), "female"),
                        (datetime.date(2001, 1, 9), None, "male"),
                        (datetime.date(1965, 10, 30), datetime.time(13, 0), "male")):
            r = build_venture_report(_core(b, t, g), "t", is_unlocked=True)
            self.assertEqual(len(re.findall(r'data-venture-section="', r["content"])), 11)
            self.assertEqual(find_banned(_text(r["content"])), [])


if __name__ == "__main__":
    unittest.main()
