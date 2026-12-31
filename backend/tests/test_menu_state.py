"""2026-12-22 메뉴 '그날 상태' 1차 — 태그 표·가점 크기·판정 범위."""
import unittest
from datetime import date, time, timedelta

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import menu_state as S
from app.engine.services.daily_menu import MENU_POOL


class MenuStateTests(unittest.TestCase):
    def test_tag_table_matches_pool(self):
        names = {m.name for m in MENU_POOL}
        self.assertEqual(set(S.TAGS), names)
        for name, periods in ((m.name, m.periods) for m in MENU_POOL):
            for meal, idx in S._MEAL_INDEX.items():
                self.assertEqual(S.PREF[name][idx] is not None, meal in periods, (name, meal))

    def test_tags_make_sense(self):
        for n in ("육개장", "알탕", "감자탕", "김치전", "잡채", "치킨텐더 샐러드"):
            self.assertNotIn("gentle", S.TAGS[n], n)
        for n in ("해물짬뽕", "제육볶음", "부대찌개", "라볶이"):
            self.assertIn("heavy", S.TAGS[n], n)
        for n in ("라볶이", "김치전", "비프스튜"):
            self.assertNotIn("light", S.TAGS[n], n)
        self.assertFalse([n for n, t in S.TAGS.items() if {"gentle", "heavy"} <= t])
        self.assertFalse([n for n, t in S.TAGS.items() if {"familiar", "new"} <= t])

    def test_bonus_is_small_and_capped(self):
        for name in S.TAGS:
            for period in ("breakfast", "lunch", "dinner"):
                for state in (None, *S.STATES):
                    value = S.bonus(name, period, state)
                    # 가점은 작게(+4까지). 12/29 부터 안 어울리는 끼니만 기운 만큼 더 깎는다.
                    out = 0 if period == "dinner" and name.endswith("죽") else S.misfit(name, period)
                    self.assertTrue(-3 - out <= value <= 4, (name, period, state))
        # 죽 저녁은 표의 선호를 쓰지 않는다(엔진 −6 하나만)
        self.assertEqual(S.bonus("전복죽", "dinner", None), 0)
        self.assertGreater(S.bonus("전복죽", "breakfast", "gentle"), S.bonus("전복죽", "breakfast", None))

    def test_misplaced_menus_lose_clearly_at_the_wrong_meal(self):
        # 12/29 정오님: 점심다운 메뉴·저녁다운 메뉴에 가중치. 오행(+5/+3)을 받아도 밀릴 만큼 벌어져야 한다.
        for dinnerish in ("후라이드치킨", "양념치킨", "간장치킨", "탕수육", "깐풍기", "닭강정"):
            self.assertGreaterEqual(S.bonus("알리오 올리오", "lunch", None) - S.bonus(dinnerish, "lunch", None), 8, dinnerish)
            self.assertEqual(S.misfit(dinnerish, "dinner"), 0)
        for lunchish in ("물냉면", "짜장면", "김치볶음밥"):
            self.assertEqual(S.misfit(lunchish, "lunch"), 0)
            self.assertGreater(S.misfit(lunchish, "dinner"), 0)

    def test_new_only_on_sanggwan_days(self):
        self.assertEqual(S._ten_god_kind("甲", "丁"), "상관")
        self.assertEqual(S._ten_god_kind("甲", "丙"), "식신")
        self.assertEqual(S._ten_god_kind("甲", "壬"), "인성")

    def test_state_is_absent_on_most_days(self):
        core = calculate_myeongri_core(BirthInput(name="t", gender="male", birth_date=date(1978, 3, 13),
                                                  birth_time=time(10, 30)), target_date=date(2026, 12, 1))
        from app.engine.services.daily import _day_ganji
        got = [S.decide(core, _day_ganji(d), d, frozenset({"warm"}))
               for d in (date(2026, 12, 1) + timedelta(days=k) for k in range(60))]
        self.assertGreaterEqual(got.count(None), 20)
        self.assertTrue(set(got) <= {None, *S.STATES})


if __name__ == "__main__":
    unittest.main()
