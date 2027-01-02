"""HTTP-boundary and database regression tests. No live Kakao or production DB."""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
import main
import account_store
import session_store
import wallet_store
import tarot_store
import tarot_service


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



class AccountSecurityTests(TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        for context in [
            patch.dict(os.environ, {'DATABASE_URL':'','RENDER':'','RENDER_SERVICE_ID':'',
                'DALHA_WARDROBE_DB':self.tmp.name+'/secure.sqlite'}),
            patch.dict(main.users_db,{},clear=True), patch.dict(main.reports_db,{},clear=True),
            patch.object(main.gyeongju_weather_cache,'get',return_value=None),
            patch.object(main,'get_saju_pillars_and_analysis',return_value={'daily_fortune':{}}),
            patch.object(main,'generate_detailed_report',return_value={'title':'테스트 해석','content':'<p>가상 해석</p>'})
        ]:
            context.start();self.addCleanup(context.stop)
        self.client=self.new_client()

    def new_client(self):
        c=TestClient(main.app,base_url='https://dalha.test',raise_server_exceptions=False)
        c.headers['X-Dalha-Request']='1'
        self.addCleanup(c.close)
        return c

    def login(self, client=None, identity='qa-owner'):
        c=client or self.client
        response=MagicMock()
        response.__enter__.return_value.read.return_value=json.dumps({'id':identity,'kakao_account':{}}).encode()
        with patch('urllib.request.urlopen',return_value=response):
            r=c.post('/api/auth/kakao',json={'kakao_id':identity,'profile_source':'kakao','access_token':'fake-test-token'})
        self.assertEqual(r.status_code,200,r.text)
        return r

    def register(self, client=None, identity='qa-owner'):
        c=client or self.client
        p=dict(user_id='user_'+identity,name='가상사용자',gender='female',birth_year=1992,
               birth_month=9,birth_day=21,calendar_type='solar',sijin_index=-1)
        r=c.post('/api/user/register-saju',json=p)
        self.assertEqual(r.status_code,200,r.text)
        return p

    def test_no_id_only_login_or_private_access(self):
        self.login();profile=self.register()
        stranger=self.new_client()
        for body in [{'kakao_id':'qa-owner'}, {'kakao_id':'qa-owner','name':'가상사용자',
                     'gender':'female','birthyear':'1992','birthday':'0921','sijin_index':-1}]:
            self.assertEqual(stranger.post('/api/auth/kakao',json=body).status_code,401)
        for method,url,kwargs in [
            ('get','/api/auth/session',{}),('get','/api/wardrobe?user_id=user_qa-owner',{}),
            ('post','/api/user/register-saju',{'json':profile}),
            ('post','/api/reports/unlock',{'json':{'user_id':'user_qa-owner','report_key':'wealth','cost':0}}),
            ('post','/api/daily-tarot/draw',{'json':{'user_id':'user_qa-owner','slot':1,'request_id':'untrusted-request1'}}),
            ('get','/api/daily-tarot/state?user_id=user_qa-owner',{})]:
            self.assertEqual(getattr(stranger,method)(url,**kwargs).status_code,401,url)

    def test_cookie_flags_restart_resume_and_logout_revocation(self):
        r=self.login();self.register()
        header=r.headers['set-cookie'].lower()
        for flag in ['httponly','secure','samesite=lax','max-age=2592000']:
            self.assertIn(flag,header)
        token=self.client.cookies.get(session_store.COOKIE)
        main.users_db.clear();main.reports_db.clear()
        resumed=self.client.get('/api/auth/session')
        self.assertEqual(resumed.status_code,200,resumed.text)
        self.assertEqual(resumed.json()['profile']['name'],'가상사용자')
        self.assertEqual(resumed.headers['cache-control'],'no-store')
        self.assertEqual(self.client.post('/api/auth/logout').status_code,200)
        replay=self.new_client();replay.cookies.set(session_store.COOKIE,token)
        self.assertEqual(replay.get('/api/auth/session').status_code,401)

    def test_opening_the_app_extends_login_but_never_revives_it(self):
        self.login();self.register()
        token=self.client.cookies.get(session_store.COOKIE);start=time.time();day=86400
        def open_app(after, client=None):
            with patch('session_store.time.time',return_value=start+after*day):
                return (client or self.client).get('/api/auth/session')
        r=open_app(20);self.assertEqual(r.status_code,200)
        header=r.headers['set-cookie'].lower()
        for flag in ['httponly','secure','samesite=lax','max-age=2592000','path=/']:
            self.assertIn(flag,header)
        self.assertEqual(self.client.cookies.get(session_store.COOKIE),token)
        again=self.new_client();again.cookies.set(session_store.COOKIE,token)
        self.assertEqual(open_app(45,again).status_code,200)   # 처음 로그인한 지 45일, 마지막으로 연 지 25일
        late=self.new_client();late.cookies.set(session_store.COOKIE,token)
        self.assertEqual(open_app(76,late).status_code,401)    # 31일 동안 열지 않음
        self.assertFalse(session_store.extend('a'*43))
        self.login();fresh=self.client.cookies.get(session_store.COOKIE)
        with patch('session_store.extend',side_effect=account_store.StorageUnavailable):
            self.assertEqual(self.client.get('/api/auth/session').status_code,200)
        session_store.revoke(fresh);self.assertFalse(session_store.extend(fresh))

    def test_expiration_rotation_and_missing_or_forged_cookie(self):
        self.login();old=self.client.cookies.get(session_store.COOKIE)
        self.login();new=self.client.cookies.get(session_store.COOKIE)
        self.assertNotEqual(old,new);self.assertIsNone(session_store.resolve(old))
        with patch('session_store.time.time',return_value=time.time()+session_store.TTL+1):
            self.assertEqual(self.client.get('/api/auth/session').status_code,401)
        self.client.cookies.clear();self.client.cookies.set(session_store.COOKIE,'a'*43)
        self.assertEqual(self.client.get('/api/auth/session').status_code,401)

    def test_kakao_identity_mismatch_missing_token_and_cross_account(self):
        self.login();profile=self.register()
        other=self.new_client();self.login(other,'qa-other');self.register(other,'qa-other')
        self.assertEqual(other.post('/api/user/register-saju',json=profile).status_code,403)
        self.assertEqual(other.get('/api/wardrobe?user_id=user_qa-owner').status_code,403)
        self.assertEqual(other.post('/api/auth/kakao',json={'kakao_id':'qa-owner'}).status_code,403)
        response=MagicMock();response.__enter__.return_value.read.return_value=b'{"id":"not-owner","kakao_account":{}}'
        with patch('urllib.request.urlopen',return_value=response):
            r=other.post('/api/auth/kakao',json={'kakao_id':'qa-owner','profile_source':'kakao','access_token':'wrong'})
        self.assertEqual(r.status_code,401)
        self.assertEqual(other.post('/api/auth/kakao',json={'kakao_id':'qa-owner','profile_source':'kakao'}).status_code,401)

    def test_csrf_and_db_failure_fail_closed(self):
        self.login();p=self.register()
        self.assertEqual(self.client.post('/api/user/register-saju',json=p,headers={'Origin':'https://evil.example'}).status_code,403)
        self.assertEqual(self.client.post('/api/user/register-saju',json=p,headers={'X-Dalha-Request':''}).status_code,403)
        with patch('session_store.resolve',side_effect=account_store.StorageUnavailable):
            self.assertEqual(self.client.get('/api/auth/session').status_code,503)
        self.assertEqual(account_store.load('user_qa-owner')['profile']['name'],'가상사용자')

    def test_report_price_idempotency_and_restart(self):
        self.login();self.register()
        body={'user_id':'user_qa-owner','report_key':'daewoon','cost':-100000}
        for _ in range(2):
            r=self.client.post('/api/reports/unlock',json=body)
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()['new_balance'],550)
            self.assertEqual(len(r.json()['unlocked_reports']),1)
        main.users_db.clear();main.reports_db.clear()
        self.login() # Verified login also must not re-grant the welcome balance.
        data=self.client.get('/api/auth/session').json()
        self.assertEqual(data['coin_balance'],550)
        self.assertEqual(len(data['unlocked_reports']),1)
        script="import json,wallet_store;print(json.dumps(wallet_store.load('user_qa-owner')))"
        restored=json.loads(subprocess.check_output([sys.executable,'-c',script],text=True))
        self.assertEqual(restored['balance'],550);self.assertEqual(len(restored['reports']),1)

    def test_gunghap_is_bought_per_partner_and_never_charged_twice_for_the_same_one(self):
        self.login();self.register()
        def body(**kw):
            b={'user_id':'user_qa-owner','report_key':'gunghap','cost':0,'partner_name':'가','relation':'연인',
               'partner_gender':'female','partner_birth_year':1990,'partner_birth_month':5,'partner_birth_day':17,
               'partner_calendar_type':'solar','partner_birth_hour':10,'partner_birth_minute':30}
            b.update(kw);return b
        post=lambda b:self.client.post('/api/reports/unlock',json=b)
        r=post(body());self.assertEqual(r.status_code,200,r.text)
        self.assertEqual((r.json()['new_balance'],len(r.json()['unlocked_reports']),r.json()['focus_index']),(750,1,0))
        # 같은 상대·같은 관계(이름만 다름) → 결제 없이 그 풀이를 돌려준다.
        r=post(body(partner_name='이름만 바꿈'))
        self.assertEqual((r.json()['new_balance'],len(r.json()['unlocked_reports']),r.json()['focus_index']),(750,1,0))
        # 다른 상대 → 새로 결제, 보관함에 하나 더.
        r=post(body(partner_name='나',partner_birth_day=18))
        self.assertEqual((r.json()['new_balance'],len(r.json()['unlocked_reports']),r.json()['focus_index']),(500,2,1))
        # 같은 상대라도 관계가 다르면 다른 풀이.
        r=post(body(relation='친구 / 지인'))
        self.assertEqual((r.json()['new_balance'],len(r.json()['unlocked_reports']),r.json()['focus_index']),(250,3,2))
        # 첫 상대를 다시 보내도 첫 풀이로 돌아가고, 잔액은 그대로.
        r=post(body())
        self.assertEqual((r.json()['new_balance'],len(r.json()['unlocked_reports']),r.json()['focus_index']),(250,3,0))
        self.assertTrue(all('partner_key' not in x for x in r.json()['unlocked_reports']))
        # 다른 풀이(daewoon 450)는 종류당 하나 규칙 그대로.
        self.assertEqual(post({'user_id':'user_qa-owner','report_key':'daewoon','cost':0}).status_code,400)
        # 복채가 모자라면 새 상대는 막힌다.
        post(body(partner_name='또',partner_birth_year=1985))
        r=post(body(partner_name='또또',partner_birth_year=1984))
        self.assertEqual(r.status_code,400);self.assertEqual(r.json()['detail'],'Insufficient coins')
        self.assertEqual(wallet_store.load('user_qa-owner')['balance'],0)

    def test_gunghap_can_be_deleted_but_other_reports_and_wrong_targets_cannot(self):
        self.login();self.register()
        def body(**kw):
            b={'user_id':'user_qa-owner','report_key':'gunghap','cost':0,'partner_name':'가','relation':'연인',
               'partner_gender':'female','partner_birth_year':1990,'partner_birth_month':5,'partner_birth_day':17,
               'partner_calendar_type':'solar','partner_birth_hour':10,'partner_birth_minute':30}
            b.update(kw);return b
        post=lambda path,b:self.client.post(path,json=b)
        post('/api/reports/unlock',body());post('/api/reports/unlock',body(partner_name='나',partner_birth_day=18))
        with patch.dict(os.environ, {'DALHA_TEST_USER_IDS':'user_qa-owner'}):   # 재물운은 아직 '곧 열려요'
            post('/api/reports/unlock',{'user_id':'user_qa-owner','report_key':'wealth','cost':0})
        reports=wallet_store.load('user_qa-owner')['reports']
        self.assertEqual([r['report_key'] for r in reports],['gunghap','gunghap','wealth'])
        title=reports[1]['report_title']
        d=lambda **kw:post('/api/reports/delete',dict({'user_id':'user_qa-owner','report_key':'gunghap','index':1,'expected_title':title},**kw))
        # 제목이 다르면(목록이 어긋남) 아무것도 지우지 않는다.
        self.assertEqual(d(expected_title='다른 제목').status_code,409)
        self.assertEqual(len(wallet_store.load('user_qa-owner')['reports']),3)
        # 궁합이 아닌 풀이는 지울 수 없다.
        self.assertEqual(d(report_key='wealth',index=2,expected_title=reports[2]['report_title']).status_code,422)
        r=d();self.assertEqual(r.status_code,200,r.text)
        self.assertEqual([x['report_key'] for x in r.json()['unlocked_reports']],['gunghap','wealth'])
        # 복채는 돌려주지 않는다.
        self.assertEqual(r.json()['new_balance'],wallet_store.load('user_qa-owner')['balance'])
        # 같은 요청을 한 번 더 보내도(더블 클릭) 다른 풀이를 지우지 않는다.
        self.assertEqual(d().status_code,409)
        self.assertEqual(len(wallet_store.load('user_qa-owner')['reports']),2)
        # 지운 상대는 다시 보면 새로 결제된다.
        before=wallet_store.load('user_qa-owner')['balance']
        r=post('/api/reports/unlock',body(partner_name='나',partner_birth_day=18))
        self.assertEqual(r.json()['new_balance'],before-250)

    def test_unverified_charge_cannot_mint_coins(self):
        self.login()
        with patch.dict(os.environ, {'DALHA_TEST_USER_IDS':''}):
            r=self.client.post('/api/user/charge-coin',json={'user_id':'user_qa-owner','amount':1000})
        self.assertEqual(r.status_code,403)
        self.assertEqual(wallet_store.load('user_qa-owner')['balance'],1000)

    def test_tester_charge_is_persistent_and_validated(self):
        self.login()
        with patch.dict(os.environ, {'DALHA_TEST_USER_IDS':'user_qa-owner'}):
            for amount in [-1, 0, 100001, 1.5, True]:
                r=self.client.post('/api/user/charge-coin',json={'user_id':'user_qa-owner','amount':amount})
                self.assertEqual(r.status_code,422)
            r=self.client.post('/api/user/charge-coin',json={'user_id':'user_other','amount':1000})
            self.assertEqual(r.status_code,403)
            r=self.client.post('/api/user/charge-coin',json={'user_id':'user_qa-owner','amount':1000})
            self.assertEqual(r.status_code,200,r.text)
            self.assertTrue(r.json()['test_only'])
        main.users_db.clear()
        self.assertEqual(self.client.get('/api/auth/session').json()['coin_balance'],2000)

    def test_concurrent_report_spend_and_insufficient_funds(self):
        wallet_store.load('user_concurrent',initial_balance=450)
        report={'report_key':'daewoon','report_title':'테스트','report_content':'테스트'}
        with ThreadPoolExecutor(max_workers=6) as pool:
            results=list(pool.map(lambda _:wallet_store.buy_report('user_concurrent','daewoon',450,report),range(10)))
        self.assertTrue(all(r['balance']==0 and len(r['reports'])==1 for r in results))
        with self.assertRaises(ValueError):
            wallet_store.buy_report('user_concurrent','wealth',220,{'report_key':'wealth'})
        self.assertEqual(wallet_store.load('user_concurrent')['balance'],0)

    def test_concurrent_date_pick_charges_each_condition_once(self):
        # 날짜 고르기는 조건(partner_key)마다 따로 산다. 같은 조건 동시 요청은 한 번만, 모자라면 하나만 산다.
        def buy(key):
            try:
                return wallet_store.buy_report('user_pick',"datepick",390,{'report_key':'datepick','partner_key':key,'report_title':'t','report_content':'t'})
            except ValueError:
                return None
        wallet_store.load('user_pick',initial_balance=500)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(buy,['pick:move','pick:open']*8))
        self.assertEqual(sum(r is not None for r in results),8)
        final=wallet_store.load('user_pick')
        self.assertEqual((final['balance'],len(final['reports'])),(110,1))

    def test_tarot_receipt_and_debit_rollback_together(self):
        users={'user_tarot-qa':{'coin':30}}
        args=dict(user_id='user_tarot-qa',slot=1,request_id='free-request-qa1',is_paid=False,day='2026-09-22')
        tarot_service.draw(users,main.TAROT_DECK,lambda d:d[0],**args)
        execute=wallet_store._execute
        def fail_update(conn,pg,sql,params=()):
            if sql.startswith('UPDATE account_assets'):raise RuntimeError('simulated commit-path failure')
            return execute(conn,pg,sql,params)
        with patch('wallet_store._execute',side_effect=fail_update), self.assertRaises(wallet_store.StorageUnavailable):
            tarot_service.draw(users,main.TAROT_DECK,lambda d:d[0],**(args|dict(slot=2,request_id='paid-request-qa2',is_paid=True)))
        self.assertEqual(wallet_store.load('user_tarot-qa')['balance'],30)
        self.assertEqual(len(tarot_store.read('user_tarot-qa','2026-09-22')),1)
        users={'user_tarot-qa':{'coin':1000}} # Simulated stale process cache.
        result=tarot_service.draw(users,main.TAROT_DECK,lambda d:d[0],**(args|dict(slot=2,request_id='paid-request-qa2',is_paid=True)))
        self.assertEqual(result['new_balance'],20)
        self.assertEqual(wallet_store.load('user_tarot-qa')['balance'],20)

    def test_report_save_failure_never_debits(self):
        self.login();self.register()
        execute=wallet_store._execute
        def fail_saved_report(conn,pg,sql,params=()):
            if sql.startswith('UPDATE account_assets') and params[0]==780:
                raise RuntimeError('simulated write failure')
            return execute(conn,pg,sql,params)
        with patch('wallet_store._execute',side_effect=fail_saved_report), \
                patch.dict(os.environ, {'DALHA_TEST_USER_IDS':'user_qa-owner'}):
            r=self.client.post('/api/reports/unlock',json={'user_id':'user_qa-owner','report_key':'wealth','cost':220})
        self.assertEqual(r.status_code,503)
        assets=wallet_store.load('user_qa-owner')
        self.assertEqual(assets['balance'],1000);self.assertEqual(assets['reports'],[])

    def _daily_after_register(self, debug_flag):
        fake={'daily_fortune':{'grade':'좋음','evidence_summary':{'overall':{'version':'x'}}}}
        with patch.dict(os.environ,{'DALHA_ENABLE_DEBUG_ENDPOINTS':debug_flag}), \
             patch.object(main,'get_saju_pillars_and_analysis',return_value=fake):
            self.login();self.register()
            return (self.client.post('/api/user/register-saju',json=dict(user_id='user_qa-owner',name='가상사용자',
                    gender='female',birth_year=1992,birth_month=9,birth_day=21,calendar_type='solar',sijin_index=-1)
                    ).json()['saju_analysis']['daily_fortune'],
                    self.client.get('/api/auth/session').json()['saju_analysis']['daily_fortune'])

    def test_evidence_summary_hidden_from_public_responses(self):
        # 화면이 안 읽는 디버깅용 값(약 8KB)이라 공개 응답에서 뺀다.
        self.assertEqual(self._daily_after_register(''),({'grade':'좋음'},{'grade':'좋음'}))

    def test_evidence_summary_shown_only_with_debug_flag(self):
        registered,resumed=self._daily_after_register('1')
        self.assertIn('evidence_summary',registered);self.assertIn('evidence_summary',resumed)
