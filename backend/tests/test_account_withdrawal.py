"""회원 탈퇴: 신청·취소·7일 유예 후 삭제·재가입 시 환영 복채 차단. 실제 카카오·운영 DB 없음."""
import json
import os
import time
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import main
import account_store
import account_withdrawal
import session_store
import wallet_store
from app.engine.services import meal_history


# 12/14 가격 변경(테마운 390·궁합 490·올해 590·평생 990, 가입 선물 250) 뒤에도 이 파일은 지갑·구매 동작을 본다.
# 숫자를 예전 값으로 고정해 계산을 그대로 두고, 실제 가격·선물은 test_pricing_1214.py 가 확인한다.
import report_access as _ra_prices, wallet_store as _ws_prices
_SAVED_PRICES = {}
def setUpModule():
    _SAVED_PRICES.update(prices=dict(_ra_prices.REPORT_PRICES), gift=_ws_prices.SIGNUP_GIFT_COINS)
    _ra_prices.REPORT_PRICES.update({"daewoon": 450, "sinnian": 300, "gunghap": 250,
        **{k: 220 for k in ("wealth", "business", "venture", "love", "health", "study", "family")}})
    _ws_prices.SIGNUP_GIFT_COINS = 1000
def tearDownModule():
    _ra_prices.REPORT_PRICES.clear(); _ra_prices.REPORT_PRICES.update(_SAVED_PRICES["prices"])
    _ws_prices.SIGNUP_GIFT_COINS = _SAVED_PRICES["gift"]


DAY = 24 * 60 * 60


class WithdrawalTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        for context in [
            patch.dict(os.environ, {'DATABASE_URL': '', 'RENDER': '', 'RENDER_SERVICE_ID': '',
                'DALHA_WARDROBE_DB': self.tmp.name + '/withdraw.sqlite',
                'DALHA_MENU_HISTORY_DB': self.tmp.name + '/menu-history.sqlite'}),
            patch.dict(main.users_db, {}, clear=True), patch.dict(main.reports_db, {}, clear=True),
            patch.object(main.gyeongju_weather_cache, 'get', return_value=None),
            patch.object(main, 'get_saju_pillars_and_analysis', return_value={'daily_fortune': {}}),
            patch.object(main, 'generate_detailed_report',
                         return_value={'title': '테스트 해석', 'content': '<p>가상 해석</p>'}),
        ]:
            context.start(); self.addCleanup(context.stop)
        # 식단 기록 DB 연결은 전역이라 임시 폴더를 가리킨 채 남지 않게 되돌린다.
        saved_db, meal_history._DB = meal_history._DB, None
        self.addCleanup(self._restore_meal_db, saved_db)
        self.client = self.new_client()

    @staticmethod
    def _restore_meal_db(saved):
        if meal_history._DB is not None:
            meal_history._DB.close()
        meal_history._DB = saved

    def new_client(self):
        c = TestClient(main.app, base_url='https://dalha.test', raise_server_exceptions=False)
        c.headers['X-Dalha-Request'] = '1'
        self.addCleanup(c.close)
        return c

    def login(self, client=None, identity='qa-leaver'):
        c = client or self.client
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {'id': identity, 'kakao_account': {}}).encode()
        with patch('urllib.request.urlopen', return_value=response):
            r = c.post('/api/auth/kakao', json={'kakao_id': identity, 'profile_source': 'kakao',
                                                'access_token': 'fake-test-token'})
        self.assertEqual(r.status_code, 200, r.text)
        return r

    def register(self, client=None, identity='qa-leaver'):
        c = client or self.client
        r = c.post('/api/user/register-saju', json=dict(age_confirmed=True, 
            user_id='user_' + identity, name='가상사용자', gender='female', birth_year=1992,
            birth_month=9, birth_day=21, calendar_type='solar', sijin_index=-1))
        self.assertEqual(r.status_code, 200, r.text)

    def withdraw(self, client=None, identity='qa-leaver', confirm=True):
        return (client or self.client).post('/api/user/withdraw',
                                            json={'user_id': 'user_' + identity, 'confirm': confirm})

    def test_withdraw_needs_confirmation_login_and_matching_account(self):
        self.login(); self.register()
        self.assertEqual(self.withdraw(confirm=False).status_code, 422)
        stranger = self.new_client()
        self.assertEqual(self.withdraw(stranger).status_code, 401)
        other = self.new_client(); self.login(other, 'qa-other'); self.register(other, 'qa-other')
        self.assertEqual(self.withdraw(other).status_code, 403)  # 남의 계정 탈퇴 불가
        self.assertIsNone(account_withdrawal.pending('user_qa-leaver'))

    def test_request_logs_out_and_login_shows_pending_then_cancel(self):
        self.login(); self.register()
        token = self.client.cookies.get(session_store.COOKIE)
        r = self.withdraw()
        self.assertEqual(r.status_code, 200, r.text)
        self.assertEqual(r.json()['delete_at'] - r.json()['requested_at'], 7 * DAY)
        self.assertIsNone(session_store.resolve(token))  # 신청과 함께 이 기기 로그아웃
        again = self.login()
        self.assertEqual(again.json()['status'], 'existing_user')
        pending = again.json()['withdrawal_pending']
        self.assertEqual(pending['delete_at'], r.json()['delete_at'])
        self.assertEqual(self.withdraw().json()['requested_at'], r.json()['requested_at'])  # 첫 신청일 유지
        self.login()
        cancel = self.client.post('/api/user/withdraw/cancel',
                                  json={'user_id': 'user_qa-leaver', 'confirm': True})
        self.assertEqual(cancel.status_code, 200)
        self.assertTrue(cancel.json()['cancelled'])
        self.assertIsNone(self.login().json()['withdrawal_pending'])

    def test_nothing_is_deleted_during_the_grace_period(self):
        self.login(); self.register(); self.withdraw()
        soon = time.time() + 6 * DAY
        self.assertEqual(account_withdrawal.purge_due(now=soon), [])
        self.assertEqual(account_store.load('user_qa-leaver')['profile']['name'], '가상사용자')

    def test_purge_deletes_everything_after_seven_days(self):
        self.login(); self.register()
        body = {'user_id': 'user_qa-leaver', 'report_key': 'daewoon', 'cost': 0}
        self.assertEqual(self.client.post('/api/reports/unlock', json=body).status_code, 200)
        self.assertEqual(wallet_store.load('user_qa-leaver')['balance'], 550)
        self.withdraw()
        done = account_withdrawal.purge_due(now=time.time() + 8 * DAY)
        self.assertEqual(done, ['user_qa-leaver'])
        self.assertIsNone(account_store.load('user_qa-leaver'))
        self.assertEqual(self.new_client().get('/api/auth/session').status_code, 401)
        self.assertIsNone(account_withdrawal.pending('user_qa-leaver'))
        # 같은 시각에 두 번 돌려도 안전하다.
        self.assertEqual(account_withdrawal.purge_due(now=time.time() + 8 * DAY), [])

    def test_cancelled_request_is_not_purged(self):
        self.login(); self.register(); self.withdraw()
        self.login()  # 신청하면 로그아웃되므로 다시 로그인해야 취소할 수 있다
        self.assertEqual(self.client.post('/api/user/withdraw/cancel',
                         json={'user_id': 'user_qa-leaver', 'confirm': True}).status_code, 200)
        self.assertEqual(account_withdrawal.purge_due(now=time.time() + 9 * DAY), [])
        self.assertIsNotNone(account_store.load('user_qa-leaver'))

    def test_rejoin_after_deletion_gets_no_welcome_coins_for_thirty_days(self):
        self.login(); self.register(); self.withdraw()
        account_withdrawal.purge_due(now=time.time() + 8 * DAY)
        main.users_db.clear(); main.reports_db.clear()
        fresh = self.new_client()
        r = self.login(fresh)
        self.assertEqual(r.json()['status'], 'new_user')
        self.assertEqual(r.json()['coin_balance'], 0)
        self.assertEqual(wallet_store.load('user_qa-leaver')['reports'], [])

    def test_rejoin_after_limit_gets_welcome_coins_again(self):
        self.login(); self.register(); self.withdraw()
        base = time.time()
        account_withdrawal.purge_due(now=base + 8 * DAY)
        after = base + 8 * DAY + account_withdrawal.REJOIN_LIMIT_SECONDS + 10
        account_withdrawal.purge_due(now=after)  # 오래된 표시 정리
        main.users_db.clear(); main.reports_db.clear()
        self.assertEqual(self.login(self.new_client()).json()['coin_balance'], 1000)

    def test_other_accounts_are_untouched(self):
        self.login(); self.register()
        other = self.new_client(); self.login(other, 'qa-keeper'); self.register(other, 'qa-keeper')
        self.withdraw()
        account_withdrawal.purge_due(now=time.time() + 8 * DAY)
        self.assertEqual(account_store.load('user_qa-keeper')['profile']['name'], '가상사용자')
        self.assertEqual(wallet_store.load('user_qa-keeper')['balance'], 1000)


class TesterResetTests(WithdrawalTests):
    """12/10 테스트 계정 전용 '처음으로 만들기': 바로 모두 지우고, 다시 로그인하면 새 계정처럼 복채 1000부터."""

    def reset(self, client=None, identity='qa-leaver', confirm=True):
        return (client or self.client).post('/api/user/test-reset',
                                            json={'user_id': 'user_' + identity, 'confirm': confirm})

    def test_only_testers_can_reset(self):
        self.login(); self.register()
        with patch.dict(os.environ, {'DALHA_TEST_USER_IDS': ''}):
            self.assertEqual(self.reset().status_code, 403)
            self.assertFalse(self.login().json().get('is_tester'))
        self.assertIsNotNone(account_store.load('user_qa-leaver'))

    def test_cannot_reset_someone_else(self):
        self.login(); self.register()
        other = self.new_client(); self.login(other, 'qa-other'); self.register(other, 'qa-other')
        with patch.dict(os.environ, {'DALHA_TEST_USER_IDS': 'user_qa-leaver'}):
            self.assertEqual(self.reset(other).status_code, 403)   # 남의 계정 id 로는 세션 경계에서 막힌다
        self.assertIsNotNone(account_store.load('user_qa-leaver'))

    def test_reset_wipes_now_and_rejoin_starts_fresh_with_welcome_coins(self):
        self.login(); self.register()
        body = {'user_id': 'user_qa-leaver', 'report_key': 'daewoon', 'cost': 0}
        self.assertEqual(self.client.post('/api/reports/unlock', json=body).status_code, 200)
        with patch.dict(os.environ, {'DALHA_TEST_USER_IDS': 'user_qa-leaver'}):
            self.assertTrue(self.login().json()['is_tester'])
            self.assertEqual(self.reset(confirm=False).status_code, 422)
            token = self.client.cookies.get(session_store.COOKIE)
            r = self.reset()
            self.assertEqual(r.status_code, 200, r.text)
            self.assertIsNone(session_store.resolve(token))          # 로그아웃
            self.assertIsNone(account_store.load('user_qa-leaver'))  # 유예 없이 바로 삭제
            self.assertIsNone(account_withdrawal.pending('user_qa-leaver'))
            again = self.login(self.new_client())
            self.assertEqual(again.json()['status'], 'new_user')      # 사주 입력부터
            self.assertEqual(again.json()['coin_balance'], 1000)      # 재가입 제한 없음
            self.assertEqual(wallet_store.load('user_qa-leaver')['reports'], [])


class PurgeRobustnessTests(TestCase):
    """12/10: 실서버의 예전 모양 표 하나가 실패해도 삭제가 이어지고, 꼭 지워야 하는 표가 실패하면 전체를 되돌린다."""

    def setUp(self):
        self.tmp = TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        ctx = patch.dict(os.environ, {'DATABASE_URL': '', 'RENDER': '', 'RENDER_SERVICE_ID': '',
                                      'DALHA_WARDROBE_DB': self.tmp.name + '/p.sqlite',
                                      'DALHA_MENU_HISTORY_DB': self.tmp.name + '/m.sqlite'})
        ctx.start(); self.addCleanup(ctx.stop)
        # 식단 기록 DB 연결은 전역이라, 임시 폴더를 가리킨 채 남으면 뒤 테스트가 '읽기 전용 DB' 오류를 낸다.
        saved_db, meal_history._DB = meal_history._DB, None
        self.addCleanup(WithdrawalTests._restore_meal_db, saved_db)

    def test_broken_optional_table_is_skipped_and_reported(self):
        from wardrobe_store import _connection, _execute
        account_withdrawal._ensure_stores()
        with _connection() as (conn, pg):   # 예전 모양: owner_key 열이 없는 tarot_days
            _execute(conn, pg, 'DROP TABLE tarot_days')
            _execute(conn, pg, 'CREATE TABLE tarot_days (who TEXT)')
        orig = account_withdrawal._ensure_stores
        with patch.object(account_withdrawal, '_ensure_stores', lambda: None):
            skipped = account_withdrawal.reset_now('user_qa-broken')
        self.assertEqual(skipped, ['tarot_days:OperationalError'])
        self.assertIsNone(account_withdrawal.pending('user_qa-broken'))

    def test_broken_critical_table_rolls_back(self):
        from wardrobe_store import _connection, _execute
        account_withdrawal._ensure_stores()
        with _connection() as (conn, pg):
            _execute(conn, pg, 'DROP TABLE account_assets')
            _execute(conn, pg, 'CREATE TABLE account_assets (who TEXT)')
        with patch.object(account_withdrawal, '_ensure_stores', lambda: None):
            with self.assertRaises(account_withdrawal.PurgeError) as caught:
                account_withdrawal.reset_now('user_qa-broken')
        self.assertEqual(caught.exception.stage, 'account_assets')


class LifetimePaidPreviewTests(WithdrawalTests):
    """12/10 정오님: 평생운세 450 복채. 안 산 사람은 원국표 + 1번 칸만 받고, 2번부터는 제목만 받는다."""

    def _preview(self):
        return self.client.post('/api/reports/preview', json={'user_id': 'user_qa-leaver', 'report_key': 'daewoon'})

    def test_preview_holds_only_first_section_and_price(self):
        from datetime import date as _d, time as _t
        from app.engine.core.models import BirthInput
        from app.engine.orchestrator import calculate_myeongri_core
        from app.engine.services import lifetime
        core = calculate_myeongri_core(BirthInput(name='가상사용자', gender='female', birth_date=_d(1992, 9, 21),
                                                  birth_time=None, time_unknown=True), target_date=_d(2026, 12, 10))
        full = lifetime.build_lifetime_overall_report(core, '가상사용자')
        self.login(); self.register()
        with patch.object(main, 'generate_detailed_report', return_value=full):
            r = self._preview()
            self.assertEqual(r.status_code, 200, r.text)
            data = r.json()
            self.assertEqual((data['status'], data['price_coins']), ('preview', 450))
            self.assertIn('data-lifetime-section="map" data-paywall="free"', data['content'])
            for hidden in ('data-lifetime-section="core"', 'data-lifetime-section="flow"', 'data-lifetime-section="turns"', 'data-lifetime-section="closing"'):
                self.assertNotIn(hidden, data['content'])      # 2번부터 본문은 보내지 않는다
            self.assertEqual(data['content'].count('class="locked-num"'), 6)
            body = {'user_id': 'user_qa-leaver', 'report_key': 'daewoon', 'cost': 0}
            self.assertEqual(self.client.post('/api/reports/unlock', json=body).status_code, 200)
            self.assertEqual(wallet_store.load('user_qa-leaver')['balance'], 550)   # 450 차감
            self.assertEqual(self._preview().json()['status'], 'owned')

    def test_unknown_shape_sends_no_body(self):
        self.assertEqual(main._lifetime_preview('<div>예전 모양</div>'), '')
