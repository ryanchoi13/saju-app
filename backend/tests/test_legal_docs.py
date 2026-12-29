"""약관·개인정보처리방침은 빈칸을 다 채운 뒤에만 공개된다 (2026-12-29)."""
import re
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import legal_docs
import main


class LegalDocsTests(unittest.TestCase):
    def filled(self):
        values = {k: f'<{k}>' for k in legal_docs._values()}
        return patch.object(legal_docs, '_values', lambda: values)

    def test_blanks_file_matches_the_documents(self):
        used = {b for n in legal_docs.TITLES for b in re.findall(r'【([^】]+)】', (legal_docs.ROOT / f'{n}.md').read_text('utf-8'))}
        self.assertEqual(used, set(legal_docs._values()))

    def test_closed_while_a_blank_is_left(self):
        c = TestClient(main.app)
        with patch.object(legal_docs, '_values', lambda: {}):
            self.assertEqual(c.get('/api/legal').json(), {'ready': False})
            self.assertEqual([c.get(p).status_code for p in ('/privacy', '/terms')], [404, 404])

    def test_open_when_filled(self):
        c = TestClient(main.app)
        with self.filled():
            self.assertEqual(c.get('/api/legal').json(), {'ready': True})
            for path in ('/privacy', '/terms'):
                r = c.get(path)
                self.assertEqual(r.status_code, 200)
                for bad in ('【', '**', '<상호>'):       # 채운 값은 글자로만 들어간다
                    self.assertNotIn(bad, r.text)
                self.assertIn('&lt;상호&gt;', r.text)


if __name__ == '__main__':
    unittest.main()
