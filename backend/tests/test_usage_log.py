"""이용 기록: 정해 둔 값만, 실서버에서만, 계정과 잇지 않고 보낸다 (2027-01-01)."""
import json
import os
import re
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

import main
import usage_log

UA = 'Mozilla/5.0 (Linux; Android 14; SM-S911N) AppleWebKit/537.36 Chrome/130 Mobile Safari/537.36'
SID = '019a0ccb-408c-728a-9df9-1ef51b742b36'


class UsageLogTests(unittest.TestCase):
    def setUp(self):
        self.sent = []
        for p in (patch.object(usage_log, 'PROJECT_KEY', 'phc_test'), patch.dict(os.environ, {'RENDER': '1'}),
                  patch.object(usage_log, 'send', self.sent.append)):
            p.start(); self.addCleanup(p.stop)
        self.c = TestClient(main.app, base_url='https://testserver')

    def post(self, body, **headers):
        return self.c.post('/api/usage', json=body, headers={'x-dalha-request': '1', 'user-agent': UA, **headers})

    def test_only_listed_values_leave(self):
        r = self.post({'event': 'buy_done', 'session': SID, 'user_id': 'user_1',
                       'props': {'product': 'love', 'price': 390, 'name': '홍길동', 'birth_year': 1980}})
        self.assertEqual(r.json(), {'on': True})
        text = json.dumps(self.sent, ensure_ascii=False)
        for bad in ('홍길동', '1980', 'birth', 'user_1', 'testclient', 'SM-S911N'):
            self.assertNotIn(bad, text)
        p = self.sent[0]['properties']
        self.assertEqual((p['풀이'], p['복채'], p['$os'], p['$session_id']), ('애정운', 390, 'Android', SID))
        self.assertIs(p['$process_person_profile'], False)
        self.assertIs(p['$geoip_disable'], True)

    def test_free_text_is_dropped_and_unknown_event_refused(self):
        self.post({'event': 'preview_open', 'props': {'product': '홍길동 1980'}})
        self.assertNotIn('풀이', self.sent[0]['properties'])
        self.assertEqual(self.post({'event': 'anything'}).status_code, 422)
        self.assertEqual(self.post({'event': ['login']}).status_code, 422)
        self.assertEqual(self.post({'event': 'login', 'props': {'x': 'a' * 2000}}).status_code, 422)
        self.assertEqual(len(self.sent), 1)

    def test_same_visitor_number_is_kept(self):
        r = self.post({'event': '$pageview', 'props': {'installed': True, 'from': 'search.naver.com'}})
        self.assertIn('HttpOnly', r.headers['set-cookie'])
        self.post({'event': 'login', 'props': {'new': True}})
        self.assertEqual(self.sent[0]['distinct_id'], self.sent[1]['distinct_id'])
        self.assertEqual(self.sent[0]['properties']['들어온 곳'], 'search.naver.com')

    def test_tester_bots_and_other_sites_are_not_counted(self):
        with patch.dict(os.environ, {'DALHA_TEST_USER_IDS': 'user_t'}), patch.object(main.session_store, 'resolve', lambda t: 'user_t'):
            self.c.cookies.set(main.session_store.COOKIE, 'x' * 43)
            self.post({'event': 'login'})
        self.assertEqual(self.post({'event': 'login'}, **{'user-agent': 'Yeti/1.1'}).json(), {'on': False})
        self.assertEqual(self.post({'event': 'login'}, **{'sec-fetch-site': 'cross-site'}).status_code, 403)
        self.assertEqual(self.sent, [])

    def test_off_without_key_or_outside_production(self):
        with patch.object(usage_log, 'PROJECT_KEY', ''):
            self.assertEqual(self.post({'event': 'login'}).json(), {'on': False})
        with patch.dict(os.environ):
            os.environ.pop('RENDER'); os.environ.pop('RENDER_SERVICE_ID', None)
            self.assertEqual(self.post({'event': 'login'}).json(), {'on': False})
        self.assertEqual(self.sent, [])

    def test_every_name_has_korean(self):
        names = {e for e in usage_log.EVENTS if e[0] != '$'} | {k for v in usage_log.EVENTS.values() for k in v}
        names |= usage_log._TAB | usage_log._PRODUCT
        self.assertEqual(names - set(usage_log.KO), set())

    def test_screen_uses_only_listed_events(self):
        root = Path(main.__file__).parent
        used = set(re.findall(r"dalhaUsage\?\.\('([^']+)'", (root / 'index.html').read_text('utf-8')))
        self.assertEqual(used, set(usage_log.EVENTS) - {'$pageview'})


if __name__ == '__main__':
    unittest.main()
