from datetime import date, time, timedelta
from unittest import TestCase

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services.daily import (
    DAILY_FORTUNE_VERSION,
    _independent_relation_counts,
    build_daily_fortune,
)


class DailyFortuneServiceTests(TestCase):
    def _core(self, target: date):
        return calculate_myeongri_core(
            BirthInput(
                name="테스트",
                gender="male",
                birth_date=date(1978, 3, 13),
                birth_time=time(10, 30),
            ),
            target_date=target,
        )

    def test_daily_fortune_reads_all_timing_layers_and_daily_ten_god(self):
        target = date(2026, 9, 8)
        result = build_daily_fortune(self._core(target), "테스트", target)

        self.assertEqual(result["engine_version"], DAILY_FORTUNE_VERSION)
        self.assertEqual(result["day_ganji"], "을유(乙酉)")
        self.assertEqual(result["day_ganji_han"], "乙酉")
        self.assertEqual(result["day_ten_god"], "겁재")
        self.assertEqual(
            result["evidence_summary"]["scope"],
            "natal+luck_cycle+annual+monthly+daily",
        )
        self.assertNotIn("일진", result["advice"])
        self.assertNotIn("겁재", result["advice"])
        self.assertIn("사람", result["advice"])

    def test_lucky_item_comes_from_confirmed_core_operation_and_element(self):
        target = date(2026, 9, 8)
        core = self._core(target)
        # Explicit renderer fixture: this is not a claim that this birth chart
        # has an established 火/protect judgment in the current research engine.
        core.synthesis = core.synthesis.model_copy(update={
            'favorable_operations': [{
                'operation': 'protect', 'elements': ['火'],
                'evidence_ids': ['fixture:confirmed-protection'],
            }],
        })
        core.semantic_state = core.semantic_state.model_copy(update={'favorable_elements': ['火']})
        result = build_daily_fortune(
            core,
            "테스트",
            target,
            current_hour=12,
        )

        self.assertEqual(result["lucky_element"], "火")
        # 2026-11-12: 행운 카드(아이템·숫자·방위)는 행운 색 1칸 오행(luck_element)을 따른다.
        from app.engine.services.daily import _ELEMENT_GUIDE
        guide = _ELEMENT_GUIDE[result["luck_element"]]
        self.assertEqual(result["lucky_number"], guide["numbers"])
        self.assertTrue(result["lucky_direction"].startswith(guide["direction"]))
        self.assertIn(result["lucky_item"], result["lucky_item_reason"])
        self.assertTrue(result['evidence_summary']['lucky_recommendation_basis']['recommendation_confirmed'])
        self.assertGreaterEqual(result["menu_pool_size"], 200)
        self.assertEqual(len(result["recommended_menus"]), 2)
        self.assertEqual([m['period'] for m in result['recommended_meals']], ['lunch','dinner'])
        self.assertEqual([m['menu'] for m in result['recommended_meals']], result['recommended_menus'])
        from app.engine.services.simple_menu import meal_comment
        self.assertEqual(result['recommended_menu_reason'], meal_comment(result['recommended_menus']))
        self.assertEqual(result["recommended_menu"], result["recommended_menus"][0])
        self.assertNotIn("diet_meal_plan", result)
        self.assertNotIn("general_meal_plan", result)
        self.assertEqual(result["menu_pool_version"], "simple-menu-v5-lunch-dinner")

    def test_unconfirmed_core_is_not_presented_as_balance_or_needed_element(self):
        target = date(2026, 9, 8)
        core = self._core(target)
        self.assertFalse(core.synthesis.favorable_operations)
        self.assertTrue(core.synthesis.pending_operations)
        result = build_daily_fortune(core, '테스트', target)
        self.assertEqual(result['evidence_summary']['primary_operation'], 'unconfirmed')
        basis = result['evidence_summary']['lucky_recommendation_basis']
        self.assertFalse(basis['recommendation_confirmed'])
        # 2026-10-11 정오님 결정: 코어 방향이 보류여도 원국 균형 + 오늘 일진으로 추정한다.
        # 다만 확정 판정처럼 말하지 않는다(보완 방향·우선입니다 금지, 참고 아이템 표기 유지).
        self.assertEqual(basis['element_source'], 'natal_balance_plus_daily')
        self.assertIn(result['lucky_element'], {'木', '火', '土', '金', '水'})
        self.assertNotIn('우선입니다', result['lucky_item_reason'])
        self.assertNotIn('보완 방향', result['talisman']['desc'])
        self.assertIn('참고 아이템', result['lucky_item_reason'])

    def test_gender_changes_item_choice_without_changing_fortune_or_element(self):
        from app.engine.services import lucky_items
        target = date(2026, 9, 8)
        core = self._core(target)
        male = build_daily_fortune(core, '테스트', target, include_menu=False)
        core.input.gender = 'female'
        female = build_daily_fortune(core, '테스트', target, include_menu=False)
        self.assertEqual(male['luck_element'], female['luck_element'])
        skip = {'lucky_item', 'lucky_item_reason', 'story', 'evidence_summary'}
        self.assertEqual({k: v for k, v in male.items() if k not in skip},
                         {k: v for k, v in female.items() if k not in skip})
        self.assertEqual(male['story']['tiers'], female['story']['tiers'])
        # 성별 태그: 파우치·헤어집게는 여성, 넥타이·머니클립은 남성 후보에만 있다.
        for god in lucky_items.BY_TEN_GOD:
            for element in '木火土金水':
                for month in range(1, 13):
                    m = lucky_items.candidates(god, element, month, 'male')
                    f = lucky_items.candidates(god, element, month, 'female')
                    self.assertFalse({'pouch', 'hairclip'} & set(m))
                    self.assertFalse({'tie', 'moneyclip'} & set(f))

    def test_fortune_changes_with_the_actual_daily_pillar(self):
        first_date = date(2026, 9, 7)
        second_date = date(2026, 9, 8)
        first = build_daily_fortune(self._core(first_date), "테스트", first_date)
        second = build_daily_fortune(self._core(second_date), "테스트", second_date)

        self.assertNotEqual(first["day_ganji"], second["day_ganji"])
        self.assertNotEqual(first["day_ten_god"], second["day_ten_god"])
        self.assertNotEqual(first["title"], second["title"])

    def test_adjacent_wealth_days_preserve_their_distinct_daily_meanings(self):
        # Regression: 2026-10-01/02 have different roles but the same money/join
        # family. Both used to display the same headline and practical action.
        first_day, second_day = date(2026, 10, 1), date(2026, 10, 2)
        first = build_daily_fortune(self._core(first_day), '테스트', first_day, include_menu=False)
        second_core = self._core(second_day)
        second = build_daily_fortune(second_core, '테스트', second_day, include_menu=False)
        self.assertEqual(first['day_ten_god'], '편재')
        self.assertEqual(second['day_ten_god'], '정재')
        for result in (first, second):
            self.assertEqual(result['evidence_summary']['overall']['primary_domains'], ['money'])
        self.assertNotEqual(first['title'], second['title'])
        self.assertNotEqual(first['advice'].split('. ')[0], second['advice'].split('. ')[0])
        self.assertNotEqual(first['unified_advice'], second['unified_advice'])
        self.assertIn('새 제안', first['unified_advice'])
        self.assertIn('이미 약속한', second['unified_advice'])
        self.assertEqual(second, build_daily_fortune(second_core, '테스트', second_day, include_menu=False))

    def test_same_members_are_not_double_counted_as_independent_evidence(self):
        members = [
            {"pillar": "day", "position": "visible_stem", "symbol": "甲"},
            {"pillar": "timing:daily", "position": "visible_stem", "symbol": "己"},
        ]
        supportive, tension = _independent_relation_counts([
            {"type": "stem_combination", "members": members},
            {"type": "stem_control", "members": members},
        ])

        self.assertEqual((supportive, tension), (0, 1))

    def test_all_ten_daily_stems_have_copy_and_practical_item(self):
        start = date(2026, 9, 7)
        results = []
        for offset in range(10):
            target = start + timedelta(days=offset)
            results.append(build_daily_fortune(self._core(target), "테스트", target))

        self.assertEqual(len({item["day_ten_god"] for item in results}), 10)
        self.assertGreaterEqual(len({item["lucky_item"] for item in results}), 4)
        # 2026-10-24 길흉 등급: 표시 점수는 50~100(모집단 분위 매핑), 단계·근거·처방이 함께 나간다.
        self.assertTrue(all(50 <= item["score"] <= 100 for item in results))
        self.assertTrue(all(item["grade"] in {"나쁨", "주의", "보통", "좋음", "아주 좋음"} for item in results))
        self.assertTrue(all(item["mode_badge"].startswith(f"{item['grade']} {item['score']}점") for item in results))
        self.assertTrue(all(item["evidence_text"] for item in results))
        self.assertTrue(all(item["lucky_item_reason"] for item in results))

    def test_short_guidance_is_connected_to_core_and_afternoon(self):
        from app.engine.semantic.queries import build_service_query
        from app.engine.services.daily_guidance import build_daily_guidance
        from app.engine.services.daily import _daily_relationships
        target = date(2026, 9, 9)
        core = self._core(target)
        query = build_service_query(core, 'daily_overall')
        expected = build_daily_guidance(query, query['timing']['daily']['ten_god'], _daily_relationships(query))
        result = build_daily_fortune(core, '테스트', target)
        # Legacy clients falling back to action must receive the same new
        # overall advice, not the previous work-focused operation template.
        self.assertEqual(result['mindset'], result['title'])
        self.assertEqual(result['action'], result['unified_advice'])
        self.assertNotEqual(result['time_flow']['afternoon'], result['unified_advice'])
        for key, value in expected['evidence'].items():
            self.assertEqual(result['evidence_summary']['guidance'][key], value)
        self.assertEqual(result['evidence_summary']['guidance']['rendered_by'],
                         result['evidence_summary']['overall']['version'])

    def test_menu_card_is_breakfast_lunch_dinner_fixed_for_the_day(self):
        # 2026-10-14 정오님: 외식·집밥 구분 없이 아침·점심·저녁 두 개씩, 몇 시에 다시 봐도 같은 메뉴.
        from app.engine.services import daily as daily_module
        from app.engine.services.daily_menu import NOT_A_MEAL, _SIMILAR
        from app.engine.services.menu_categories import menu_category
        start = date(2026, 10, 1)
        previous, repeats, ramen = None, 0, 0
        for offset in range(14):
            target = start + timedelta(days=offset)
            core = self._core(target)
            cards = build_daily_fortune(core, "테스트", target, current_hour=8)["menu_curation"]
            self.assertEqual([(c["mode"], c["label"]) for c in cards],
                             [("breakfast", "아침"), ("lunch", "점심"), ("dinner", "저녁")])
            for hour in (13, 21):     # 시간이 바뀌어도 같은 메뉴 (캐시 없이 다시 계산해도)
                daily_module._MENU_CACHE.clear()
                later = build_daily_fortune(core, "테스트", target, current_hour=hour)["menu_curation"]
                self.assertEqual([c["menus"] for c in later], [c["menus"] for c in cards])
            meals = {c["mode"]: c["menus"] for c in cards}
            all_names = [name for menus in meals.values() for name in menus]
            self.assertEqual(len(all_names), 6)
            self.assertEqual(len(set(all_names)), 6, (target, meals))           # 같은 날 끼니끼리 겹침 없음
            self.assertFalse(set(meals["breakfast"]) & NOT_A_MEAL)              # 음료는 아침 한 끼로 내지 않음
            for menus in meals.values():                                        # 한 끼의 두 메뉴는 다른 종류
                kinds = [_SIMILAR.get(menu_category(n), menu_category(n)) for n in menus]
                self.assertEqual(len(set(kinds)), 2, (target, menus))
            ramen += "라면" in meals["lunch"] + meals["dinner"]
            if previous:
                repeats += sum(bool(set(meals[m]) & set(previous[m])) for m in meals)
            previous = meals
        self.assertLessEqual(repeats, 1)     # 어제 같은 끼니와 같은 메뉴: 무상태 재계산이라 아주 드물게만
        self.assertLessEqual(ramen, 3)

    def test_tteokbokki_is_a_lunch_or_dinner_option_but_not_breakfast(self):
        from app.engine.services.daily_menu import MENU_POOL
        item = next(m for m in MENU_POOL if m.name == "떡볶이")
        self.assertLessEqual({"lunch", "dinner"}, set(item.periods))
        self.assertNotIn("breakfast", item.periods)

    def test_lunch_and_dinner_follow_the_reviewed_split(self):
        # 2026-10-14 정오님 편집표: 점심 전용 59개, 저녁 전용 30개, 나머지는 둘 다.
        from app.engine.services.daily_menu import MENU_POOL
        from app.engine.services.daily_menu_copy import LUNCH_ONLY, DINNER_ONLY
        from app.engine.services.menu_categories import menu_category
        names = {item.name for item in MENU_POOL}
        self.assertEqual((LUNCH_ONLY | DINNER_ONLY) - names, set())
        self.assertFalse(LUNCH_ONLY & DINNER_ONLY)
        self.assertEqual(menu_category("탕수육"), "chinese_dish")   # '탕' 때문에 국으로 분류되던 것
        for offset in range(14):
            target = date(2026, 10, 1) + timedelta(days=offset)
            meals = {c["mode"]: c["menus"]
                     for c in build_daily_fortune(self._core(target), "테스트", target, current_hour=12)["menu_curation"]}
            self.assertFalse(set(meals["lunch"]) & DINNER_ONLY, (target, meals["lunch"]))
            self.assertFalse(set(meals["dinner"]) & LUNCH_ONLY, (target, meals["dinner"]))

    def test_lunch_chicken_moves_to_dinner(self):
        # 2026-12-29 정오님: 양념치킨은 저녁, 알리오 올리오는 점심으로 서로 바꾼다. 못 바꾸는 날은 점심만 다시 고른다.
        from app.engine.services import daily as daily_module
        from app.engine.services.simple_menu import DINNER_CHICKEN
        from unittest.mock import patch
        target = date(2026, 12, 29)

        def run(lunch, dinner):
            scripted = {12: lunch, 19: dinner}
            real = daily_module.recommend_daily_menus

            def fake(**kw):
                if kw["target_date"] == target and kw["current_hour"] in scripted and kw["count"] == 2:
                    return {"menus": list(scripted[kw["current_hour"]])}
                return real(**kw)
            daily_module._MENU_CACHE.clear()
            with patch.object(daily_module, "recommend_daily_menus", fake):
                cards = build_daily_fortune(self._core(target), "테스트", target, current_hour=12)["menu_curation"]
            daily_module._MENU_CACHE.clear()
            return {c["mode"]: c["menus"] for c in cards}

        meals = run(["양념치킨", "비빔밥"], ["알리오 올리오", "김치찌개"])
        self.assertEqual(meals["lunch"], ["알리오 올리오", "비빔밥"])
        self.assertEqual(meals["dinner"], ["양념치킨", "김치찌개"])
        meals = run(["비빔밥", "후라이드치킨"], ["족발", "곱창전골"])      # 저녁 둘 다 저녁 전용
        self.assertEqual(meals["dinner"], ["족발", "곱창전골"])
        self.assertEqual(meals["lunch"][0], "비빔밥")
        self.assertEqual(len(set(meals["lunch"])), 2)
        self.assertFalse(set(meals["lunch"]) & (DINNER_CHICKEN | daily_module.daily_menu_copy.DINNER_ONLY))
