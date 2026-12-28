"""부모·형제운 테마 (2026-12-28): 무료 2칸 + 유료 6칸, 잠금 원칙, 쓰지 않는 말, 칸끼리 어긋나지 않는지."""
import datetime as dt
import html
import random
import re
import unittest

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import family_sections as sec
from app.engine.services.annual_copy import find_banned
from app.engine.services.family import analyse, branch_link, build_family_report, family_years, seat_state

PAID = ("father", "mother", "siblings", "decisions", "own_home", "timing")
FORBIDDEN = re.compile(r"사망|돌아가시|질병|이혼|불효|연을 끊|말을 듣지 마|결혼해야만|반드시 결혼")


def _core(d=dt.date(1978, 3, 13), t=dt.time(11, 0), g="male", today=dt.date(2026, 12, 28)):
    return calculate_myeongri_core(BirthInput(name="t", gender=g, birth_date=d, birth_time=t, time_unknown=t is None), target_date=today)


def _people(n, seed=1228):
    r = random.Random(seed)
    for _ in range(n):
        yield _core(dt.date(1955, 1, 1) + dt.timedelta(days=r.randrange(18500)), dt.time(r.randrange(24), 30), r.choice(["male", "female"]))


def _text(content):
    return html.unescape(re.sub(r"<[^>]+>", " ", content))


class FamilyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = _core()
        cls.people = list(_people(60))

    def test_bank_words(self):
        for s in sec.all_sentences():
            self.assertEqual(find_banned(s), [], s)
            self.assertIsNone(FORBIDDEN.search(s), s)
            self.assertIsNone(re.search(r"수 있어요|수 있습니다|일지도", s), s)

    def test_locked_has_no_paid_text(self):
        paid = sec.all_sentences()
        for unlocked in (False, "true", 1, None):
            c = build_family_report(self.core, "정오", is_unlocked=unlocked)["content"]
            for key in PAID:
                self.assertNotIn(f'data-family-section="{key}"', c)
            self.assertIn('data-paywall-cta="theme-family"', c)
        for bank in (sec.FATHER, sec.MOTHER, sec.SIBLINGS, sec.DECISION, sec.OWN_HOME):
            for head, *_ in bank.values():
                self.assertNotIn(head, c)
        self.assertTrue(paid)

    def test_every_person_gets_full_reading(self):
        for core in self.people:
            c = build_family_report(core, "정오", is_unlocked=True)["content"]
            for key in ("home", "patterns", *PAID):
                self.assertIn(f'data-family-section="{key}"', c)
            self.assertEqual(len(set(re.findall(r'data-family-pattern="(\w+)"', c))), 3)
            self.assertEqual(len(re.findall(r'data-family-decision="', c)), 3)
            self.assertGreaterEqual(len(re.findall(r'data-family-year="\d{4}"', c)), 1)
            self.assertNotRegex(_text(c), r"\{\w+\}|⟦|⟧")

    def test_unknown_birth_time(self):
        c = build_family_report(_core(t=None), "정오", is_unlocked=True)["content"]
        self.assertIn('data-family-section="timing"', c)

    def test_judgement_rules(self):
        self.assertEqual(seat_state("avoid", "avoid"), "burden")
        self.assertEqual(seat_state("good", "avoid"), "mixed")
        self.assertEqual(seat_state("ok", "good"), "help")
        self.assertEqual((branch_link("卯", "戌"), branch_link("卯", "酉"), branch_link("卯", "寅")), ("bind", "clash", "free"))

    def test_reference_chart(self):
        """戊午 乙卯 甲戌 己巳: 부모·형제 자리가 모두 겁재, 목이 피할 기운."""
        a = analyse(self.core)
        self.assertEqual({k: a[k] for k in ("seat", "father", "mother", "siblings", "own_home", "link", "business")},
                         dict(seat="burden", father="pressed", mother="none", siblings="rival", own_home="ease", link="bind", business="rob"))
        self.assertEqual([(r["year"], r["kind"]) for r in family_years(self.core)], [(2029, "move"), (2030, "warm"), (2032, "friction")])

    def test_marriage_is_not_promised_as_the_fix(self):
        body = " ".join(sec.OWN_HOME["ease"])
        self.assertIn("결혼식이 아니에요", body)
        self.assertIn("아직 혼자라면", body)

    def test_sections_agree(self):
        """가족의 말을 거르라고 한 사람에게 사업·계약은 가족과 함께하라고 하지 않는다. 그 반대도."""
        for core in self.people:
            a = analyse(core)
            if a["seat"] == "burden":
                self.assertNotEqual(a["business"], "help")
                self.assertNotEqual(a["house"], "good")
            if a["seat"] == "help":
                self.assertNotEqual(a["house"], "avoid")


if __name__ == "__main__":
    unittest.main()
