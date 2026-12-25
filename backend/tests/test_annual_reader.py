"""Paid annual reader: evidence, copy isolation, 12 months and safe upgrades."""
import json
import os
from copy import deepcopy
from datetime import date, time
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock, patch
from concurrent.futures import ThreadPoolExecutor

import main
import wallet_store
from fastapi.testclient import TestClient
from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services.annual import build_annual_overall_report
from app.engine.services import annual_v2
from app.engine.services.annual_editorial import NARRATIVE_VERSION, GROUPS, ROLES


# 12/14 가격 변경(테마운 390·궁합 490·올해 590·평생 990, 가입 선물 250) 뒤에도 이 파일은 지갑·구매 동작을 본다.
# 숫자를 예전 값으로 고정해 계산을 그대로 두고, 실제 가격·선물은 test_pricing_1214.py 가 확인한다.
import report_access as _ra_prices, wallet_store as _ws_prices
_SAVED_PRICES = {}
def setUpModule():
    _SAVED_PRICES.update(prices=dict(_ra_prices.REPORT_PRICES), gift=_ws_prices.SIGNUP_GIFT_COINS)
    _ra_prices.REPORT_PRICES.update({"daewoon": 450, "sinnian": 300, "gunghap": 250,
        **{k: 220 for k in ("wealth", "business", "venture", "love", "health", "study")}})
    _ws_prices.SIGNUP_GIFT_COINS = 1000
def tearDownModule():
    _ra_prices.REPORT_PRICES.clear(); _ra_prices.REPORT_PRICES.update(_SAVED_PRICES["prices"])
    _ws_prices.SIGNUP_GIFT_COINS = _SAVED_PRICES["gift"]



class AnnualReaderTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = calculate_myeongri_core(BirthInput(name='가상검증', gender='female',
            birth_date=date(1992,5,16), birth_time=time(8)), target_date=date(2026,9,23))
        cls.report = build_annual_overall_report(cls.core, '가상검증', 2026)

    def test_approved_structure_twelve_months_and_reading_volume(self):
        r = self.report
        self.assertEqual(r['narrative_version'], NARRATIVE_VERSION)
        self.assertEqual(r['month_schema'], 'dalha.month.v3')
        months = r['evidence_summary']['months']
        self.assertEqual([m['month'] for m in months], list(range(1,13)))
        for month in months:
            self.assertEqual(month['representative_date'], f"2026-{month['month']:02}-15")
            least = 8 if month['reading'].get('depth') == 'long' else 3   # 12/25: 특별한 게 없는 달은 짧게
            self.assertGreaterEqual(len(month['reading']['sentences']), least)
            self.assertEqual(annual_v2.validate_month(month['reading']), [])
        for m in range(1,13):
            self.assertEqual(r['content'].count(f'data-report-month="{m}"'), 1)
        for area, _ in annual_v2.AREAS:
            self.assertEqual(r['content'].count(f'data-report-domain="{area}"'), 1)
        centers = r['reading']['centers']
        self.assertGreaterEqual(len(centers), 1)
        self.assertEqual(r['content'].count('data-central="true"'), len(centers))
        self.assertEqual(r['reading']['areas'][0]['area'], centers[0]['area'])
        for token in ('<details', '<summary', 'annual-evidence'):
            self.assertNotIn(token, r['content'])
        self.assertEqual(annual_v2.validate_year(r['reading']), [])
        self.assertIn('data-representative-date="2026-07-01"', r['content'])
        self.assertEqual(r['content'].count('data-period-basis="monthly"'), 1)
        # 절기 기간은 실제 달력 라이브러리로 계산한다(2026년 10월 = 한로~입동 전).
        self.assertIn('data-term="한로"', r['content'])
        self.assertEqual(r['content'].count('class="annual-month-period"'), 12)
        sentences = [s for m in months for s in m['reading']['sentences']]
        self.assertEqual(len(sentences), len(set(sentences)))

    def test_daily_layers_cannot_change_the_annual_report(self):
        copy = self.core.model_copy(deep=True)
        copy.timing.daily = {}; copy.timing.monthly = {}
        self.assertEqual(build_annual_overall_report(copy, '가상검증', 2026), self.report)

    def test_different_births_use_different_calculated_readings_not_fictional_samples(self):
        other = calculate_myeongri_core(BirthInput(name='가상검증', gender='female',
            birth_date=date(1985,11,2), birth_time=time(19)), target_date=date(2026,9,23))
        self.assertNotEqual(self.report['content'], build_annual_overall_report(other, '가상검증', 2026)['content'])
        for token in ('지우님', '하린님', '도윤님', '당신의 가장 큰 강점', '반드시 성공', '질병이 생깁니다'):
            self.assertNotIn(token, self.report['content'])
        self.assertEqual(len(ROLES), 10)

    def test_name_is_escaped_and_unknown_hour_never_invented(self):
        core = calculate_myeongri_core(BirthInput(name='검증', gender='male',
            birth_date=date(2000,7,4), time_unknown=True), target_date=date(2026,9,23))
        r = build_annual_overall_report(core, '<img src=x onerror=alert(1)>', 2026)
        self.assertNotIn('<img', r['content']); self.assertNotIn('<img', r['title'])
        self.assertIsNone(core.natal_facts.pillars.get('hour'))

    def test_birth_year_skips_prebirth_months_and_prebirth_year_rejected(self):
        core = calculate_myeongri_core(BirthInput(name='검증', gender='female',
            birth_date=date(2026,9,23), time_unknown=True), target_date=date(2026,9,23))
        report = build_annual_overall_report(core, '검증', 2026)
        self.assertEqual(report['content'].count('출생 전 기간'), 8)
        self.assertIn('data-representative-date="2026-09-23"', report['content'])
        self.assertIn('출생한 달의 15일이 출생 전이면 출생일을 사용', report['content'])
        self.assertEqual(report['evidence_summary']['months'][0]['representative_date'], '2026-09-23')
        with self.assertRaises(ValueError): build_annual_overall_report(core, '검증', 2025)


def without_saju(value):
    """옛 풀이는 처음 열 때 '산 사주' 기록(saju_key·basis)이 붙는다(11/23). 그 기록만 빼고 비교한다."""
    if isinstance(value, list):
        return [without_saju(v) for v in value]
    if isinstance(value, dict):
        return {k: without_saju(v) for k, v in value.items() if k not in ('saju_key', 'basis')}
    return value


class AnnualRefreshTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        for context in [patch.dict(os.environ, {'DATABASE_URL':'','RENDER':'','RENDER_SERVICE_ID':'',
                           'DALHA_WARDROBE_DB':tmp.name+'/refresh.sqlite'}),
                        patch.dict(main.users_db,{},clear=True), patch.dict(main.reports_db,{},clear=True),
                        patch.object(main.gyeongju_weather_cache,'get',return_value=None),
                        patch.object(main,'get_saju_pillars_and_analysis',return_value={'daily_fortune':{}})]:
            context.start(); self.addCleanup(context.stop)
        self.client = TestClient(main.app, base_url='https://dalha.test', raise_server_exceptions=False)
        self.client.headers['X-Dalha-Request']='1'; self.addCleanup(self.client.close)
        response=MagicMock(); response.__enter__.return_value.read.return_value=b'{"id":"annual-owner","kakao_account":{}}'
        with patch('urllib.request.urlopen',return_value=response):
            self.assertEqual(self.client.post('/api/auth/kakao',json=dict(kakao_id='annual-owner',profile_source='kakao',access_token='test')).status_code,200)
        self.owner='user_annual-owner'
        self.client.post('/api/user/register-saju',json=dict(user_id=self.owner,name='검증',gender='female',
            birth_year=1992,birth_month=5,birth_day=16,calendar_type='solar',sijin_index=-1)).raise_for_status()
        self.original=dict(report_key='sinnian',report_title='2025 기존 운세',
            report_content='<div data-report-year="2025"><p>보존할 원문</p></div>',created_at='2025.02.01')
        self.body=dict(user_id=self.owner)

    def seed(self):
        wallet_store.buy_report(self.owner,'sinnian',300,self.original)
        # 이미 최신 버전인 다른 풀이: 올해 운세를 고칠 때 함께 바뀌지 않아야 한다 (11/06 love-v3부터 상태 없는 애정운도 최신화 대상)
        from app.engine.services.love import LOVE_NARRATIVE_VERSION
        wallet_store.buy_report(self.owner,'love',220,dict(report_key='love',report_content='별도 풀이',narrative_version=LOVE_NARRATIVE_VERSION))

    def session_reports(self):
        main.users_db.clear(); main.reports_db.clear()
        response = self.client.get('/api/auth/session')
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()['unlocked_reports']

    def test_opening_the_archive_brings_the_annual_reading_up_to_date(self):
        self.seed()
        reports = self.session_reports()
        annual = reports[0]
        self.assertEqual(annual['narrative_version'], NARRATIVE_VERSION)
        self.assertEqual(annual['report_year'], 2025)           # 산 해를 그대로 유지
        self.assertEqual(annual['created_at'], '2025.02.01')    # 결제일 유지
        self.assertIn('data-report-year="2025"', annual['report_content'])
        self.assertNotIn('previous_versions', annual)          # 이전 원문은 화면에 보내지 않음
        self.assertEqual(reports[1]['report_content'], '별도 풀이')
        state = wallet_store.load(self.owner)
        self.assertEqual(state['balance'], 480)                # 추가 차감 없음
        self.assertEqual(without_saju(state['reports'][0]['previous_versions']), [self.original])   # 서버에는 보관
        with patch('main.generate_detailed_report', side_effect=AssertionError('must not regenerate')):
            self.assertEqual(self.session_reports(), reports)

    def test_unknown_year_is_left_as_it_was(self):
        self.original.update(report_content='<p>연도 없음</p>', report_title='이전 풀이')
        self.seed()
        self.assertEqual(self.session_reports()[0]['report_content'], '<p>연도 없음</p>')
        self.assertEqual(without_saju(wallet_store.load(self.owner)['reports'][0]), self.original)

    def test_generation_failure_keeps_the_old_reading(self):
        self.seed(); before = wallet_store.load(self.owner)
        with patch('main.generate_detailed_report', side_effect=ValueError('bad profile')):
            self.assertEqual(self.session_reports()[0]['report_content'], self.original['report_content'])
        self.assertEqual(without_saju(wallet_store.load(self.owner)), before)

    def test_storage_failure_keeps_the_old_reading_and_balance(self):
        self.seed(); before = wallet_store.load(self.owner)
        execute = wallet_store._execute
        def fail(conn, pg, sql, params=()):
            if sql.startswith('UPDATE account_assets') and NARRATIVE_VERSION in str(params):
                raise RuntimeError('simulated storage failure')
            return execute(conn, pg, sql, params)
        with patch('wallet_store._execute', side_effect=fail):
            self.assertEqual(self.session_reports()[0]['report_content'], self.original['report_content'])
        self.assertEqual(without_saju(wallet_store.load(self.owner)), before)

    def test_old_refresh_endpoints_are_gone(self):
        self.seed()
        for path in ('/api/reports/refresh-annual', '/api/reports/refresh'):
            self.assertIn(self.client.post(path, json=dict(user_id=self.owner, report_key='sinnian')).status_code,
                          (404, 405))

    def test_concurrent_upgrades_append_history_once_and_do_not_debit(self):
        self.seed()
        replacement=dict(report_title='2025 새 풀이',report_content='<p>새 원고</p>',
            narrative_version=NARRATIVE_VERSION,report_year=2025,refreshed_at='2026-09-23',profile_basis='current_saved_profile')
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _:wallet_store.refresh_owned_annual(self.owner,self.original,replacement),range(8)))
        state=wallet_store.load(self.owner)
        self.assertEqual(state['balance'],480)
        self.assertEqual(without_saju(state['reports'][0]['previous_versions']),[self.original])
        with self.assertRaises(ValueError):
            wallet_store.refresh_owned_annual(self.owner,dict(self.original,report_content='stale'),
                dict(replacement,narrative_version='future-version'))
