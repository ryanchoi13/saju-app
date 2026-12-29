"""약관·처리방침 공개 조건, 가입 확인 기록, 탈퇴 때 삭제 (2026-12-29)."""
import os
import re
import tempfile
import unittest
from unittest.mock import patch

from fastapi import HTTPException

import account_withdrawal
import consent_store
import legal_docs
import main

USER = 'user_consent-qa'
PROFILE = dict(user_id=USER, name='가상', gender='female', birth_year=1990, birth_month=5, birth_day=20,
               calendar_type='solar', birth_hour=10, birth_minute=30)


class LegalConsentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        env = patch.dict(os.environ, {'DALHA_WARDROBE_DB': os.path.join(self.tmp.name, 'w.sqlite')})
        env.start(); self.addCleanup(self.tmp.cleanup); self.addCleanup(env.stop)
        main.users_db[USER] = {'user_id': USER, 'coin': 0, 'profile_complete': False}
        self.addCleanup(main.users_db.pop, USER, None)

    def register(self, **extra):
        return main.register_saju(main.RegisterSajuRequest(**PROFILE, **extra))

    def filled(self):
        values = {k: ('2027-01-01' if k == '시행일' else f'<{k}>') for k in legal_docs._values()}
        return patch.object(legal_docs, '_values', lambda: values)

    def test_blanks_file_matches_the_documents(self):
        used = {b for n in legal_docs.TITLES for b in re.findall(r'【([^】]+)】', (legal_docs.ROOT / f'{n}.md').read_text('utf-8'))}
        self.assertEqual(used, set(legal_docs._values()))

    def test_pages_open_only_when_every_blank_is_filled(self):
        with patch.object(legal_docs, '_values', lambda: {}):
            self.assertFalse(legal_docs.ready())
        with self.filled():
            self.assertTrue(legal_docs.ready())
            for name in legal_docs.TITLES:
                page = legal_docs.page(name)
                self.assertNotIn('【', page)
                self.assertNotIn('**', page)
                self.assertNotIn('<상호>', page)          # 채운 값은 글자로만 들어간다
                self.assertIn('&lt;상호&gt;', page)

    def test_first_sign_up_needs_age_and_is_recorded_once(self):
        with patch.object(legal_docs, 'ready', lambda: False):
            with self.assertRaises(HTTPException) as e:
                self.register()
            self.assertEqual(e.exception.status_code, 422)
            self.assertIsNone(consent_store.load(USER))
            self.register(age_confirmed=True)
            first = consent_store.load(USER)
            self.assertTrue(first['age_confirmed_at']); self.assertIsNone(first['terms_agreed_at'])
            self.register()                               # 정보 수정은 다시 묻지 않는다
            self.assertEqual(consent_store.load(USER), first)
        self.assertNotIn('age_confirmed', main.account_store.load(USER)['profile'])

    def test_terms_are_required_once_published(self):
        with self.filled():
            with self.assertRaises(HTTPException):
                self.register(age_confirmed=True)
            self.register(age_confirmed=True, terms_agreed=True)
            self.assertEqual(consent_store.load(USER)['terms_version'], '2027-01-01')

    def test_withdrawal_deletes_the_record(self):
        consent_store.record(USER, now=1)
        account_withdrawal.request(USER, now=1)
        self.assertTrue(account_withdrawal.purge_account(USER, now=account_withdrawal.GRACE_SECONDS + 2))
        self.assertIsNone(consent_store.load(USER))


if __name__ == '__main__':
    unittest.main()
