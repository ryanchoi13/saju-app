"""가입할 때 확인한 것(만 14세 이상, 약관 동의)과 그 시각. 계정마다 한 줄, 처음 기록을 남긴다."""
import time

from account_store import owner_key
from wardrobe_store import _connection, _execute


def initialize():
    with _connection() as (conn, pg):
        _execute(conn, pg, '''CREATE TABLE IF NOT EXISTS account_consents (
            owner_key VARCHAR(64) PRIMARY KEY, age_confirmed_at BIGINT NOT NULL,
            terms_version VARCHAR(40) NOT NULL DEFAULT '', terms_agreed_at BIGINT)''')


def record(user_id, terms_version='', now=None):
    """terms_version 이 비어 있으면 약관이 아직 공개 전이라 나이 확인만 남긴다."""
    initialize()
    now = int(now if now is not None else time.time())
    with _connection() as (conn, pg):
        _execute(conn, pg, '''INSERT INTO account_consents(owner_key,age_confirmed_at,terms_version,terms_agreed_at)
            VALUES(%s,%s,%s,%s) ON CONFLICT(owner_key) DO NOTHING''',
                 (owner_key(user_id), now, terms_version, now if terms_version else None))


def load(user_id):
    initialize()
    with _connection() as (conn, pg):
        row = _execute(conn, pg, '''SELECT age_confirmed_at,terms_version,terms_agreed_at
            FROM account_consents WHERE owner_key=%s''', (owner_key(user_id),)).fetchone()
    return dict(age_confirmed_at=row[0], terms_version=row[1], terms_agreed_at=row[2]) if row else None
