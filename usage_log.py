"""이용 기록 (2027-01-01 정오님): 방문·다시 온 날·어떤 풀이를 열었는지를 PostHog(미국 서버)에 남긴다.

- 브라우저가 아니라 우리 서버가 보낸다 → 이용자의 IP 주소가 PostHog 로 가지 않는다.
- 아래 표에 있는 이름과 값만 보낸다. 이름·생년월일·사주·풀이 내용·회원번호는 보낼 길이 없다.
- 사람 구분은 아무 뜻 없는 임의 번호 쿠키 하나. 계정과 잇지 않는다.
- 열쇠가 비어 있거나 실서버(Render)가 아니면 아무것도 보내지 않는다.
"""
import json
import os
import re
import urllib.request
import uuid

from report_access import REPORT_PRICES

PROJECT_KEY = os.getenv('DALHA_POSTHOG_KEY') or 'phc_q5sKYaPXZ8SARDwnSp56NShASjbUSw6GbtAMFmdWRtVu'   # 공개용 쓰기 전용 키(1/1 정오님 계정)
ENDPOINT = 'https://us.i.posthog.com/i/v0/e/'
COOKIE = 'dalha_visitor'
COOKIE_TTL = 365 * 24 * 60 * 60
MAX_BODY = 1000

_PRODUCT = set(REPORT_PRICES)
_TAB = {'today', 'saju', 'theme', 'mypage'}
# 기록 이름 → 함께 보낼 수 있는 값
EVENTS = {
    '$pageview': {'installed': bool, 'from': 'host'},
    'login': {'new': bool},
    'signup_done': {},
    'tab_open': {'tab': _TAB},
    'daily_detail_open': {},
    'preview_open': {'product': _PRODUCT},
    'sample_open': {'product': _PRODUCT},
    'buy_click': {'product': _PRODUCT, 'enough': bool},
    'buy_done': {'product': _PRODUCT, 'price': int},
    'reading_open': {'product': _PRODUCT, 'free': bool},
    'charge_open': {'for_product': bool},
    'charge_done': {'amount': int},
}
# PostHog 화면에서 정오님이 바로 읽도록 우리말 이름으로 보낸다($로 시작하는 것은 PostHog 약속이라 그대로).
KO = {
    'login': '로그인', 'signup_done': '가입 완료', 'tab_open': '탭 열기', 'daily_detail_open': '오늘의 운세 자세히 보기',
    'preview_open': '미리보기 열기', 'sample_open': '샘플 보기', 'buy_click': '풀이 사기 누름', 'buy_done': '풀이 삼',
    'reading_open': '산 풀이 읽기', 'charge_open': '충전 화면 열기', 'charge_done': '충전 완료',
    'installed': '앱으로 설치', 'from': '들어온 곳', 'new': '처음 온 사람', 'tab': '탭', 'product': '풀이', 'enough': '복채 충분',
    'price': '복채', 'free': '무료 풀이', 'for_product': '풀이 사려다 충전', 'amount': '충전한 복채',
    'today': '나의 오늘', 'saju': '나의 사주', 'theme': '테마운', 'mypage': '나의 달하',
    'daewoon': '평생운세', 'sinnian': '올해운세', 'gunghap': '궁합', 'wealth': '재물운', 'business': '직업운', 'venture': '사업운',
    'love': '애정운', 'health': '건강운', 'study': '학업운', 'family': '가족운',
    'datepick': '날짜 고르기',
}

_HOST = re.compile(r'[a-z0-9.-]{1,80}\Z')


def enabled():
    return bool(PROJECT_KEY and (os.getenv('RENDER') or os.getenv('RENDER_SERVICE_ID')))


def _ok(rule, value):
    if rule is bool:
        return isinstance(value, bool)
    if rule is int:
        return type(value) is int and 0 <= value <= 1000000
    if not isinstance(value, str):
        return False
    return bool(_HOST.match(value)) if rule == 'host' else value in rule


def clean(event, props):
    """허용한 기록이면 허용한 값만 골라 돌려주고, 아니면 None."""
    if not isinstance(event, str) or event not in EVENTS:
        return None
    props = props if isinstance(props, dict) else {}
    return {k: props[k] for k, rule in EVENTS[event].items() if k in props and _ok(rule, props[k])}


def _uuid(value):
    try:
        return str(uuid.UUID(str(value)))
    except ValueError:
        return None


def visitor(cookie):
    return _uuid(cookie) if cookie else None


def device(agent):
    a = (agent or '').lower()
    os_name = ('iOS' if re.search(r'iphone|ipad|ipod', a) else 'Android' if 'android' in a else
               'Windows' if 'windows' in a else 'Mac OS X' if 'mac os' in a else 'Other')
    app = next((name for mark, name in (('kakaotalk', '카카오톡'), ('naver', '네이버 앱'), ('instagram', '인스타그램'),
                                        ('samsungbrowser', '삼성 인터넷'), ('edg', 'Edge'), ('whale', '웨일'),
                                        ('crios', 'Chrome'), ('chrome', 'Chrome'), ('safari', 'Safari')) if mark in a), 'Other')
    return {'$os': os_name, '$browser': app, '$device_type': 'Mobile' if os_name in ('iOS', 'Android') else 'Desktop'}


def is_bot(agent):
    return not agent or bool(re.search(r'bot|crawl|spider|yeti|headless|lighthouse|preview|facebookexternalhit|scrap|python|curl', agent.lower()))


def payload(event, props, who, session, agent):
    named = {KO[k]: KO.get(v, v) if k != 'from' and isinstance(v, str) else v for k, v in props.items()}
    body = {**named, **device(agent), '$process_person_profile': False, '$geoip_disable': True}
    if event == '$pageview':
        body['$current_url'] = 'https://dalha.kr/'
        body['$pathname'] = '/'
        body['$host'] = 'dalha.kr'
    if _uuid(session):
        body['$session_id'] = _uuid(session)
    return {'api_key': PROJECT_KEY, 'event': KO.get(event, event), 'distinct_id': who, 'properties': body}


def send(data):
    """응답을 보낸 뒤에 부른다. 실패해도 서비스에는 영향이 없다."""
    try:
        req = urllib.request.Request(ENDPOINT, json.dumps(data).encode(), {'Content-Type': 'application/json', 'User-Agent': 'dalha-server'})
        urllib.request.urlopen(req, timeout=4).close()
        return True
    except Exception as exc:
        print('usage log skipped:', type(exc).__name__)
        return False
