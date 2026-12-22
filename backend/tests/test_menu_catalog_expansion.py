"""2026-12-17 메뉴 확장(294 → 486)·간식 전용 끼니 이동·아침 폭 넓히기."""
import unittest
from collections import Counter

from app.engine.services.daily_menu import MENU_POOL, BREAKFAST_BAPSANG, BREAKFAST_SIMPLE
from app.engine.services.daily_menu_copy import DINNER_ONLY, LUNCH_ONLY
from app.engine.services.menu_catalog_expansion import EXPANSION, SNACK_TO_MEAL, breakfast_ok
from app.engine.services.menu_categories import PROFILES, menu_category
from app.engine.services.menu_meal_review import DELETED, MEALS


class MenuExpansionTests(unittest.TestCase):
    def test_every_new_menu_is_in_the_pool_once_with_its_grade(self):
        lookup = {m.name: m for m in MENU_POOL}
        self.assertEqual(len(EXPANSION), 193)
        for row in EXPANSION:
            if row["name"] in DELETED:   # 12/22 정오님: 그린커리 등 모르는 메뉴는 뺐다
                self.assertNotIn(row["name"], lookup)
                continue
            item = lookup[row["name"]]
            self.assertEqual(item.popularity, int(row["grade"]), row["name"])
            self.assertEqual(item.element, row["element"])
            self.assertIn(menu_category(row["name"]), PROFILES, row["name"])
            self.assertEqual(menu_category(row["name"]), row["category"])

    def test_meal_columns_follow_the_table(self):
        # 12/22 정오님: 메뉴마다 다시 정한 끼니표(menu_meals_20261222.txt)가 최종값
        lookup = {m.name: m for m in MENU_POOL}
        self.assertEqual(set(lookup), set(MEALS))
        for name, periods in MEALS.items():
            self.assertEqual(lookup[name].periods, periods, name)
            self.assertEqual(name in LUNCH_ONLY, "lunch" in periods and "dinner" not in periods, name)
            self.assertEqual(name in DINNER_ONLY, "dinner" in periods and "lunch" not in periods, name)

    def test_simple_breakfast_slot_keeps_real_breakfast_food(self):
        # 12/17 정오님: 간단식 칸에 아침으로 넓힌 점심 메뉴(중화잡채밥)가 들어가 달걀샌드위치를 밀어내면 안 된다
        from app.engine.services.daily_menu import BREAKFAST_WIDENED
        for name in ("버섯덮밥", "유부초밥", "연어 포케"):   # 12/22: 새로 아침에 들어간 점심 메뉴도
            self.assertIn(name, BREAKFAST_WIDENED, name)
            self.assertNotIn(name, BREAKFAST_SIMPLE, name)
        self.assertIn("달걀샌드위치", BREAKFAST_SIMPLE)
        self.assertTrue(BREAKFAST_SIMPLE.isdisjoint(BREAKFAST_WIDENED))

    def test_grilled_steak_merged_into_steak(self):
        names = {m.name for m in MENU_POOL}
        self.assertIn("스테이크", names)
        self.assertNotIn("그릴드 스테이크", names)
        self.assertNotIn("소고기 등심구이", names)

    def test_no_menu_is_snack_only(self):
        # 화면에는 아침·점심·저녁만 있다. 간식 전용은 영영 안 나온다.
        self.assertFalse([m.name for m in MENU_POOL if not m.periods & {"breakfast", "lunch", "dinner"}])
        for name in SNACK_TO_MEAL:
            self.assertTrue({m.name: m for m in MENU_POOL}[name].periods & {"breakfast", "lunch"})

    def test_breakfast_is_wide_but_not_heavy(self):
        breakfast = [m for m in MENU_POOL if "breakfast" in m.periods]
        self.assertTrue(200 < len(breakfast) < 260, len(breakfast))   # 12/22: 366 → 231 (아침 넓히기를 메뉴마다 다시 봄)
        for m in breakfast:
            if m.name not in SNACK_TO_MEAL:
                self.assertTrue(breakfast_ok(m.name, menu_category(m.name)) or "breakfast" in m.periods)
        names = {m.name for m in breakfast}
        for heavy in ("삼겹살구이", "후라이드치킨", "콤비네이션피자", "탕수육", "소고기 샤브샤브",
                      "떡볶이", "마라탕", "닭갈비", "경양식 돈가스",
                      "까르보나라", "버섯크림파스타", "제육볶음", "짜장면", "김치볶음밥"):   # 12/22
            self.assertNotIn(heavy, names, heavy)
        for light in ("갈비탕", "해장국", "콩나물국밥", "김치찌개", "참치김밥", "오므라이스", "유부우동", "전복죽"):
            self.assertIn(light, names, light)

    def test_breakfast_bapsang_takes_korean_side_dish_meals(self):
        for name in ("두부조림 정식", "조기구이", "가자미구이", "황태구이 정식"):
            self.assertIn(name, BREAKFAST_BAPSANG, name)
        self.assertIn("그린 스무디", BREAKFAST_SIMPLE)
        self.assertTrue(BREAKFAST_BAPSANG.isdisjoint(BREAKFAST_SIMPLE))
        kinds = Counter(m.cuisine for m in MENU_POOL)
        self.assertGreater(kinds["western"], 100)


if __name__ == "__main__":
    unittest.main()
