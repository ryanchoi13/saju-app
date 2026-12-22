"""2026-12-22 끼니표(정오님 + 말랑이 검토) — 대표 결정이 그대로 들어갔는지."""
import unittest

from app.engine.services.daily_menu import MENU_POOL
from app.engine.services.menu_categories import menu_category
from app.engine.services.menu_meal_review import DELETED, DINNER_LIGHT

B, L, D = "breakfast", "lunch", "dinner"


class MealReviewTests(unittest.TestCase):
    def setUp(self):
        self.p = {m.name: m.periods for m in MENU_POOL}

    def test_deleted_and_renamed(self):
        for name in DELETED | {"연근조림 정식"}:
            self.assertNotIn(name, self.p)
        self.assertIn("연근조림", self.p)

    def test_no_pasta_pizza_chinese_or_fried_rice_at_breakfast(self):
        for name, periods in self.p.items():
            if menu_category(name) in {"pasta", "pizza", "chinese_dish", "chinese_noodles"}:
                self.assertEqual(periods & {B, L, D}, {L, D}, name)
            if menu_category(name) == "fried_rice" and name != "오므라이스":
                self.assertNotIn(B, periods, name)
        self.assertIn(B, self.p["오므라이스"])

    def test_noodles_only_four_at_breakfast(self):
        morning = {n for n, p in self.p.items() if menu_category(n) == "noodles" and B in p}
        self.assertEqual(morning, {"양지 소고기 쌀국수", "유부우동", "닭고기쌀국수", "매운 소고기 쌀국수"})

    def test_named_decisions(self):
        cases = {"선지해장국": {B, L, D}, "감자탕": {B, L, D}, "김치찌개": {L, D}, "김치국": {B, L, D}, "부대찌개": {L, D},
                 "닭볶음탕": {L, D}, "닭갈비": {D}, "김밥": {B, L, "snack"}, "주먹밥": {B, L},
                 "낫토밥": {B}, "콘수프와 모닝빵": {B}, "비프스튜": {D}, "유부초밥": {B, L, D},
                 "연어 포케": {B, L, D}, "잡채": {B, L, D}, "두부김치": {D}, "간장계란밥": {B, L},
                 "시저샐러드": {B, L}, "치킨텐더 샐러드": {L, D}, "훠궈": {D}, "만두전골": {L, D},
                 "후라이드치킨": {L, D}, "탕수육": {L, D}, "해물찜": {D}, "채소 듬뿍 아귀찜": {L, D},
                 "장어구이": {L, D}, "해파리냉채": {L, D}, "치킨 또띠아 랩": {B, L, D}, "샤오롱바오": {L, D}}
        for name, periods in cases.items():
            self.assertEqual(self.p[name], frozenset(periods), name)

    def test_all_porridge_same_meals_and_lighter_at_dinner(self):
        juk = [n for n in self.p if menu_category(n) == "porridge" and n.endswith("죽")]
        self.assertGreaterEqual(len(juk), 12)
        for n in juk:
            self.assertTrue({B, L, D} <= self.p[n], n)
            self.assertIn(n, DINNER_LIGHT)


if __name__ == "__main__":
    unittest.main()
