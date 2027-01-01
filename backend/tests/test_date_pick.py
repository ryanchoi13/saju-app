"""날짜 고르기(택일) 2027-01-01: 계산, 글, 구매."""
import random
import re
import unittest
from datetime import date, time
from unittest.mock import patch

import main
from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import date_pick as dp
from app.engine.services import date_pick_copy as copy
from app.engine.services import date_pick_report as report


def person(y, m, d, h, gender, name='정오님'):
    birth = None if h is None else time(h, 30)
    core = calculate_myeongri_core(BirthInput(name='x', gender=gender, birth_date=date(y, m, d), birth_time=birth,
                                              time_unknown=birth is None), target_date=date(2027, 1, 1))
    return dp.Person(core, name, gender, y)


def text(html):
    return re.sub(r'<[^>]+>', ' ', html)


class Calendar(unittest.TestCase):
    # 공개된 2027·2028년 공휴일 표를 그대로 옮긴 것(대체공휴일·선거일 포함).
    OFFICIAL = {
        2027: '1/1 2/6 2/7 2/8 2/9 3/1 5/1 5/3 5/5 5/13 6/6 7/17 7/19 8/15 8/16 9/14 9/15 9/16 10/3 10/4 10/9 10/11 12/25 12/27',
        2028: '1/1 1/26 1/27 1/28 3/1 4/12 5/1 5/2 5/5 6/6 7/17 8/15 10/2 10/3 10/4 10/5 10/9 12/25',
    }

    def test_every_holiday_matches(self):
        for year, listed in self.OFFICIAL.items():
            want = {date(year, *map(int, x.split('/'))) for x in listed.split()}
            self.assertEqual(set(dp.holidays(year)[0]), want, year)
        self.assertEqual({d.month for d in dp.holidays(2027)[1]}, {2, 9})

    def test_punishment_seen_when_branch_repeats(self):
        # 해·달에 일지와 같은 글자가 있으면 daily_score 는 일지 형을 해·달 형으로만 적는다. 택일은 직접 본다.
        for birth, slipped in (((1975, 12, 11, 11), date(2027, 2, 26)), ((1979, 7, 15, 12), date(2027, 4, 1)),
                               ((1984, 10, 21, 16), date(2027, 3, 25))):
            p = person(*birth, 'male')
            good, _ = dp.find(p, 'move', date(2027, 2, 1), 3, 'any')
            self.assertTrue(good)
            self.assertNotIn(slipped, [r['d'] for r in good])
            self.assertFalse([r['gz'] for r in good if dp.punishes(r['gz'][1], p.branch)])
        self.assertTrue(dp.punishes('子', '卯') and dp.punishes('午', '午') and dp.punishes('戌', '未'))
        self.assertFalse(dp.punishes('子', '子') or dp.punishes('子', '丑'))

    def test_luck_table(self):
        # 조견표: 여 18세 줄 = 남 50세 줄, 여 25세 줄 = 남 51세 줄
        self.assertEqual(dp.luck_by_branch(18, 'female'), dp.luck_by_branch(50, 'male'))
        self.assertEqual(dp.luck_by_branch(25, 'female'), dp.luck_by_branch(51, 'male'))


class Picking(unittest.TestCase):
    def setUp(self):
        self.me = person(1985, 6, 11, 9, 'male')

    def test_rules_hold_for_every_good_day(self):
        for topic in ('contract', 'move', 'open', 'interview'):
            days = 'weekday' if topic in dp.OFFICE_TOPICS else 'any'
            good, picks = dp.find(self.me, topic, date(2027, 2, 1), 3, days)
            self.assertTrue(picks, topic)
            full, feast = dp.holidays(2027)
            for r in good:
                self.assertGreaterEqual(self.me.evaluate(r['d'])['score'], 80)     # 홈에서도 '좋음'인 날
                self.assertNotIn(r['luck'], dp.BAD_LUCK)
                self.assertNotEqual(dp.CLASH[r['gz'][1]], self.me.branch)
                self.assertNotIn(r['d'], full if topic in dp.OFFICE_TOPICS else feast)
            for a in picks:
                for b in picks:
                    if a is not b:
                        self.assertGreaterEqual(abs((a['d'] - b['d']).days), 7)

    def test_nothing_to_sell_when_no_day(self):
        with patch.object(dp, 'judge', lambda *a: None):
            self.assertIsNone(report.build(self.me, 'move', 'own', date(2027, 2, 1), 1, 'any'))


class Writing(unittest.TestCase):
    def test_many_people(self):
        rnd, made = random.Random(7), 0
        for i in range(25):
            a, b = (person(rnd.randint(1960, 2003), rnd.randint(1, 12), rnd.randint(1, 28), rnd.choice([None, *range(24)]),
                           rnd.choice(['male', 'female']), n) for n in ('민준님', '서아님'))
            for topic in dp.TOPICS:
                option = rnd.choice(list(copy.OPTIONS[topic]) or [''])
                r = report.build(a, topic, option, date(2027, rnd.randint(1, 9), 2), 6 if topic == 'meet' else 3, 'any',
                                 b if topic == 'meet' else None)
                if not r:
                    continue
                made += 1
                t = text(r['content'])
                self.assertIsNone(re.search(r'[{}]|None|을/를|은/는|전통|옛 ', t), t)
                self.assertNotIn('<div></div>', r['content'])
                for head in ('왜 ', '술술 풀릴 일', '조심할 일', '빠뜨리기 쉬운 것'):
                    self.assertIn(head, t)
        self.assertGreater(made, 100)

    def test_other_bought_date_is_told(self):
        me = person(1985, 6, 11, 9, 'male')
        best = report.build(me, 'open', 'food', date(2027, 2, 1), 3, 'any')['best']
        r = report.build(me, 'open', 'food', date(2027, 2, 1), 3, 'any', None, [('집 계약하는 날', best)])
        self.assertIn('집 계약하는 날', text(r['content']))


class Buying(unittest.TestCase):
    """서버 창구: 지갑은 메모리로 바꿔 끼운다."""

    def setUp(self):
        self.user = dict(name='<b>정오</b>', gender='male', birth_year=1985, birth_month=6, birth_day=11, calendar_type='solar',
                         sijin_index=5, birth_hour=9, birth_minute=30, profile_complete=True, coin=800)
        self.state = dict(balance=800, reports=[])
        main.users_db['user_dp'] = self.user
        main.reports_db['user_dp'] = self.state['reports']

        def buy(user_id, key, cost, rep):
            self.state['balance'] -= cost
            self.state['reports'].append(rep)
            return self.state
        for p in (patch.object(main, 'hydrate_account', lambda u: self.user), patch.object(main.wallet_store, 'buy_report', buy),
                  patch.object(main, '_kst_today', lambda: date(2027, 1, 20))):
            p.start(); self.addCleanup(p.stop)
        self.addCleanup(main.users_db.pop, 'user_dp', None)
        self.addCleanup(main.reports_db.pop, 'user_dp', None)

    def req(self, **kw):
        return main.UnlockReportRequest(**{**dict(user_id='user_dp', report_key='datepick', cost=1, pick_topic='move', pick_option='own',
                                                  pick_start='2027-02', pick_months=3, pick_days='any'), **kw})

    def test_price_once_and_no_double_charge(self):
        first = main.unlock_report(self.req())
        self.assertEqual(first['new_balance'], 410)                # 화면이 보낸 값(1)이 아니라 서버 가격 390
        again = main.unlock_report(self.req())
        self.assertEqual((again['new_balance'], again['focus_index'], len(self.state['reports'])), (410, 0, 1))
        self.assertNotIn('<b>정오</b>', self.state['reports'][0]['report_content'])
        shown = first['unlocked_reports'][0]
        for hidden in ('partner_key', 'basis', 'saju_key'):
            self.assertNotIn(hidden, shown)

    def test_check_tells_count_but_not_dates(self):
        r = main.check_date_pick(self.req())
        self.assertEqual(set(r), {'count', 'picks', 'owned'})
        self.assertGreater(r['count'], 0)
        main.unlock_report(self.req())
        self.assertEqual(main.check_date_pick(self.req())['owned'], 0)

    def test_empty_period_is_not_charged(self):
        with patch.object(main.date_pick, 'judge', lambda *a: None):
            with self.assertRaises(main.HTTPException):
                main.unlock_report(self.req())
        self.assertEqual(self.state, dict(balance=800, reports=[]))

    def test_bad_choices(self):
        for bad in (dict(pick_topic='surgery'), dict(pick_option='x'), dict(pick_months=12), dict(pick_start='2026-12'), dict(pick_start='2029-01'),
                    dict(pick_start='2027-13'), dict(pick_topic='interview', pick_option='', pick_days='weekend'), dict(pick_topic='meet', pick_option='', pick_months=3)):
            with self.assertRaises(main.HTTPException, msg=str(bad)):
                main.unlock_report(self.req(**bad))
        self.assertEqual(self.state['balance'], 800)

    def test_past_days_are_never_offered(self):
        main.unlock_report(self.req(pick_start='2027-01'))
        self.assertGreater(self.state['reports'][0]['pick_best'], '2027-01-20')

    def test_sample(self):
        main._SAMPLE_CACHE.clear()
        r = main.sample_reading(main.SampleRequest(report_key='datepick'))
        self.assertIn('이사하는 날', r['report_title'])
        main._SAMPLE_CACHE.clear()


if __name__ == '__main__':
    unittest.main()
