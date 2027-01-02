import re
import hashlib
import html as _html
import json
import os
import sys
import logging
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))
from datetime import date, time
from app.engine.korean import josa
from app.engine.constants import GAN_KO, GAN_WUXING, ZHI_KO
from app.engine.facts.hidden_stems_display import display_hidden_stems
from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import (
    build_annual_overall_report,
    build_compatibility_report,
    build_daily_fortune,
    build_lifetime_career_report,
    build_lifetime_health_report,
    build_lifetime_love_report,
    build_lifetime_overall_report,
    build_lifetime_study_report,
    build_lifetime_wealth_report,
)
import wardrobe_store
import meal_set_store as menu_store
import tarot_service
import legal_docs
import usage_log
from app.engine.services import date_pick, date_pick_copy, date_pick_report
import uuid
import account_store
import session_store
import wallet_store
import account_withdrawal
import report_access
import account_security
from style_context import build_style_contexts
from fashion_v2.daily_colors import continuation_caption, outfit_color, palette_color, todays_lucky_tones
from app.engine.services.element_balance import tongguan_day
from fashion_v2.svg_recommendation import build_svg_catalog_contexts
from fashion_v2 import look_engine
from fashion_v2.live_selector import (
    connect_selector,
    initialize_storage as initialize_outfit_storage,
    selected_guidance,
    storage_health as outfit_storage_health,
)
from app.engine.services.annual_editorial import NARRATIVE_VERSION as ANNUAL_NARRATIVE_VERSION
from app.engine.services.element_balance import natal_balance
from app.engine.services.now_me_copy import DAY_MASTER_ROWS
from fashion_v2.weather_service import gyeongju_weather_cache, weather_api_payload
from fastapi import BackgroundTasks, FastAPI, HTTPException, Response, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import datetime
import os
import random

 
app = FastAPI(title="DALHA - Style Destiny Backend Engine")
app.mount("/assets", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "assets")), name="assets")

# HTML and executable assets change between deploys. Meta tags do not control
# HTTP caches, and stale HTML can keep importing an old illustration module.
@app.middleware("http")
async def revalidate_client_code(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path == "/" or path.startswith("/design/") or (path.startswith("/assets/") and path.endswith((".html", ".js", ".css"))):
        response.headers["Cache-Control"] = "no-store, max-age=0"
    elif path.startswith(("/assets/dalha-illustrations/", "/assets/dalha-looks/")) and path.endswith((".webp", ".png", ".json")):
        # A picture and its colour-layer map must come from the same deploy. Without a header the
        # browser guesses a lifetime and may pair yesterday's picture with today's map (2026-10-14:
        # old low-top sneakers painted with the new running-shoe region). Revalidate every time;
        # unchanged files cost one 304.
        response.headers["Cache-Control"] = "no-cache"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://dalha.kr", "https://www.dalha.kr"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- In-Memory DB Models ---
users_db: Dict[str, Dict[str, Any]] = {}
reports_db: Dict[str, List[Dict[str, Any]]] = {}


def hydrate_account(user_id):
    """Caches are for rendering only; database state always wins."""
    saved = account_store.load(user_id)
    previous = users_db.get(user_id, {})
    # 12/10: 메모리 캐시로 지갑을 새로 만들지 않는다. 처음으로 만들기·탈퇴 삭제 직후 다른 요청(또는 다른 작업자)의
    # 낡은 캐시가 옛 복채·옛 풀이를 되살리던 문제. 지갑이 없으면 늘 새 계정 값(가입 선물, 재가입 제한은 wallet_store 가 판단).
    assets = wallet_store.load(user_id, initial_balance=wallet_store.SIGNUP_GIFT_COINS, initial_reports=[])
    user = dict(previous, user_id=user_id, kakao_id=user_id[5:], coin=assets['balance'])
    if saved:
        user.update(saved['profile'], profile_complete=saved['confirmed'])
    users_db[user_id] = user
    reports_db[user_id] = assets['reports']
    return user


account_security.install(app, hydrate_account)

# --- Request/Response Models ---
class KakaoAuthRequest(BaseModel):
    kakao_id: str = Field(min_length=1, max_length=50, pattern=r"^[A-Za-z0-9_-]+$")
    name: Optional[str] = None
    gender: Optional[str] = None
    birthyear: Optional[str] = None
    birthday: Optional[str] = None
    birthday_type: Optional[str] = None
    sijin_index: Optional[int] = None
    birth_hour: Optional[int] = None
    birth_minute: Optional[int] = None
    profile_source: str = Field(default="saved", pattern=r"^(saved|kakao)$")
    is_leap_month: bool = False
    access_token: Optional[str] = Field(default=None, max_length=4096)

NAME_MAX = 20     # 풀이 문장에 이름이 들어간다. 화면 입력칸(maxlength)과 같은 값.


class RegisterSajuRequest(BaseModel):
    user_id: str
    name: str
    gender: str
    birth_year: int
    birth_month: int
    birth_day: int
    calendar_type: str
    sijin_index: int = -1
    # 정확한 출생 시각(한국 벽시계). 있으면 sijin_index 보다 우선한다.
    birth_hour: Optional[int] = None
    birth_minute: Optional[int] = None

class WardrobeItemRequest(BaseModel):
    user_id: str
    category: str = Field(min_length=1, max_length=50)
    nickname: Optional[str] = Field(default="", max_length=100)
    colors: List[str] = Field(min_length=1, max_length=8)
    materials: List[str] = Field(min_length=1, max_length=8)

class UnlockReportRequest(BaseModel):
    user_id: str
    report_key: str
    cost: int
    sub_option: Optional[str] = "기본"
    partner_name: Optional[str] = Field(default="상대방", max_length=NAME_MAX)
    relation: Optional[str] = "인연/조화"
    partner_gender: Optional[str] = None
    partner_birth_year: Optional[int] = None
    partner_birth_month: Optional[int] = None
    partner_birth_day: Optional[int] = None
    partner_calendar_type: Optional[str] = "solar"
    partner_sijin_index: Optional[int] = -1
    # 상대방의 정확한 출생 시각(한국 벽시계). 있으면 partner_sijin_index 보다 우선한다.
    partner_birth_hour: Optional[int] = None
    partner_birth_minute: Optional[int] = None
    # 날짜 고르기(datepick)
    pick_topic: Optional[str] = None
    pick_option: Optional[str] = ''
    pick_start: Optional[str] = Field(default=None, pattern=r'^\d{4}-\d{2}$')
    pick_months: int = 3
    pick_days: Optional[str] = 'any'

class ChargeCoinRequest(BaseModel):
    user_id: str
    amount: int = Field(gt=0, le=100000, strict=True)

# --- Saju Calculation Constants & Engine ---
CHEONGAN = ["갑", "을", "병", "정", "무", "기", "경", "신", "임", "계"]
JIJI = ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]

SIJIN_LABELS = [
    "자(子)시", "축(丑)시", "인(寅)시", "묘(卯)시", "진(辰)시", "사(巳)시",
    "오(午)시", "미(未)시", "신(申)시", "유(酉)시", "술(戌)시", "해(亥)시",
]
_ELEMENT_KEY = {"木": "wood", "火": "fire", "土": "earth", "金": "metal", "水": "water"}
_STRENGTH_LABEL = {
    "extremely_weak": "매우 신약(身弱)",
    "weak": "신약(身弱)",
    "balanced": "중화(中和)",
    "strong": "신강(身强)",
    "extremely_strong": "매우 신강(身强)",
}
# 2026-11-08 '나의 사주' 오행 구성 아래 한 줄(배지 대신): 강약 + 보완 기운.
# 보완 기운 = element_balance.natal_balance 1순위 — 행운 색·점수 카드가 쓰는 값과 같다.
# 강약 보류(약 70%)는 '판정 보류' 대신 '강약 치우침 없음'으로 적고, 근거는 접힘에 둔다.
_STRENGTH_SHORT = {
    "extremely_weak": "매우 신약", "weak": "신약", "balanced": "강약 치우침 없음",
    "strong": "신강", "extremely_strong": "매우 신강",
}
_ELEMENT_KO_LABEL = {"木": "목(木)", "火": "화(火)", "土": "토(土)", "金": "금(金)", "水": "수(水)"}


def _strength_summary(core) -> dict:
    state = str(core.synthesis.strength_state or "")
    natal = natal_balance(core)
    support = natal["primary"]
    if state in {"strong", "extremely_strong"}:
        basis = "월령·통근과 비겁·인성의 힘을 종합하면 일간이 강한 신강(身强)입니다. 억부(抑扶)의 원칙에 따라 넘치는 힘을 덜어 주는 기운을 보완 기운으로 봅니다."
    elif state in {"weak", "extremely_weak"}:
        basis = "월령·통근과 비겁·인성의 힘을 종합하면 일간이 약한 신약(身弱)입니다. 억부(抑扶)의 원칙에 따라 일간에 힘을 보태는 기운을 보완 기운으로 봅니다."
    elif natal.get("method") == "gungtong_johu":
        basis = "일간을 돕는 힘과 덜어내는 힘이 비등해 억부로 강약을 단정하지 않습니다. 보완 기운은 태어난 계절과 일간을 함께 보는 조후(調候)로 정합니다."
    else:
        basis = "일간을 돕는 힘과 덜어내는 힘이 비등해 억부로 강약을 단정하지 않습니다. 보완 기운은 원국에 부족한 기운과 계절의 조후(調候)를 함께 따져 정합니다."
    return {
        "strength": _STRENGTH_SHORT.get(state, "강약 치우침 없음"),
        "support_element": support,
        "support_label": _ELEMENT_KO_LABEL[support],
        "basis": basis,
    }

# 화면용 오행 구성 비율. 천간 1칸, 지지 1칸을 동일 총량으로 두고
# 지지 1칸은 엔진의 지장간(본기·중기·여기)에 전통적 상대 비중으로 배분한다.
# 이는 길흉/강약 점수가 아니며 월령·통근·합충·조후는 진단 엔진에서 별도 평가한다.
_HIDDEN_STEM_COMPOSITION_WEIGHTS = {
    "子": {"main": 1.0},
    "丑": {"main": 0.6, "middle": 0.3, "residual": 0.1},
    "寅": {"main": 16 / 30, "middle": 7 / 30, "residual": 7 / 30},
    "卯": {"main": 1.0},
    "辰": {"main": 0.6, "middle": 0.3, "residual": 0.1},
    "巳": {"main": 16 / 30, "middle": 7 / 30, "residual": 7 / 30},
    "午": {"main": 0.7, "middle": 0.3},
    "未": {"main": 0.6, "middle": 0.3, "residual": 0.1},
    "申": {"main": 16 / 30, "middle": 7 / 30, "residual": 7 / 30},
    "酉": {"main": 1.0},
    "戌": {"main": 0.6, "middle": 0.1, "residual": 0.3},
    "亥": {"main": 0.7, "middle": 0.3},
}


def _sijin_midpoint(sijin: int) -> time | None:
    """Return a representative midpoint for the two-hour UI time range."""

    if not 0 <= sijin <= 11:
        return None
    return time((sijin * 2) % 24, 30)


def _valid_clock(hour, minute) -> bool:
    return (isinstance(hour, int) and not isinstance(hour, bool) and 0 <= hour <= 23
            and isinstance(minute, int) and not isinstance(minute, bool) and 0 <= minute <= 59)


def _sijin_from_clock(hour: int, minute: int) -> int:
    """Map a clock time to the legacy UI 시진 range (자시 23:30~01:29 ...)."""

    return ((hour * 60 + minute + 30) // 120) % 12


def _birth_clock(sijin, birth_hour=None, birth_minute=None) -> time | None:
    """Exact birth time when saved; otherwise the legacy 시진 midpoint."""

    if _valid_clock(birth_hour, birth_minute):
        return time(birth_hour, birth_minute)
    return _sijin_midpoint(int(sijin if sijin is not None else -1))


def _birth_time_text(sijin, birth_hour=None, birth_minute=None) -> str:
    if _valid_clock(birth_hour, birth_minute):
        # 6/11 슬라이드 코멘트: 시각만으론 어느 시진인지 안 보이므로 시진을 함께 적는다. 예) 10시 30분(사시)생
        return f"{birth_hour}시 {birth_minute:02d}분({JIJI[_sijin_from_clock(birth_hour, birth_minute)]}시)생"
    sijin = int(sijin if sijin is not None else -1)
    return SIJIN_LABELS[sijin] + "생" if 0 <= sijin <= 11 else "생시 미상"


def _partner_clock_fields(req) -> Dict[str, Any] | None:
    """상대방 출생 시각을 검증해 partner dict 용 필드로 돌려준다. 잘못되면 None."""

    hour, minute = req.partner_birth_hour, req.partner_birth_minute
    if hour is not None or minute is not None:
        if not _valid_clock(hour, minute):
            return None
        return {"sijin_index": _sijin_from_clock(hour, minute), "birth_hour": hour, "birth_minute": minute}
    if req.partner_sijin_index is None or not -1 <= req.partner_sijin_index <= 11:
        return None
    return {"sijin_index": req.partner_sijin_index, "birth_hour": None, "birth_minute": None}


def _partner_identity(req, partner_clock) -> str:
    """궁합: 같은 상대·같은 관계인지 알아보는 지문. (12/25 정오님: 화면에 풀이 대상을 보이려고 상대 정보는
    풀이에 partner_basis 로 따로 저장한다. 이 지문은 같은 상대를 알아보는 데만 쓴다.)

    이름은 넣지 않는다(같은 사람을 이름만 바꿔 다시 사는 일을 막는다). 관계는 넣는다(연인/동업은 풀이가 다르다).
    """
    raw = json.dumps([req.partner_gender, req.partner_birth_year, req.partner_birth_month, req.partner_birth_day,
                      req.partner_calendar_type, partner_clock.get("birth_hour"), partner_clock.get("birth_minute"),
                      partner_clock.get("sijin_index"), req.relation], ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


# --- 산 풀이는 '산 사주'에 묶인다 (11/23 정오님 결정) ---------------------------
# 한 번 사서 내 정보만 바꿔 가며 다른 사람 풀이를 보는 일을 막는다. 풀이를 살 때의 사주(basis)를 풀이에 함께
# 저장하고, 지금 저장된 사주와 같을 때만 '내 풀이'로 본다. 태어난 시간만 달라도 다른 사주다(예외 없음).
# 이름은 사주가 아니므로 지문에 넣지 않는다. basis·saju_key 는 서버에만 두고 화면에는 표시용 한 줄만 보낸다.
SAJU_FIELDS = ('gender', 'birth_year', 'birth_month', 'birth_day',
               'calendar_type', 'sijin_index', 'birth_hour', 'birth_minute')
SAJU_BOUND_KEYS = ('sinnian', 'daewoon', 'wealth', 'business', 'venture', 'love', 'health', 'study', 'family')


def _saju_key(user: Dict[str, Any]) -> str:
    raw = '|'.join(str(user.get(field)) for field in SAJU_FIELDS)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:24]


def _report_basis(user: Dict[str, Any]) -> Dict[str, Any]:
    return dict({field: user.get(field) for field in SAJU_FIELDS}, name=user.get('name') or '회원')


def _basis_label(basis: Dict[str, Any]) -> str:
    calendar = {'lunar': ' (음력)', 'leap': ' (음력 윤달)'}.get(basis.get('calendar_type'), '')
    return f"{basis.get('name')} · {basis.get('birth_year')}.{basis.get('birth_month')}.{basis.get('birth_day')}{calendar}"


SIJIN_NAMES = ('자시', '축시', '인시', '묘시', '진시', '사시', '오시', '미시', '신시', '유시', '술시', '해시')


def _basis_detail(basis: Dict[str, Any]) -> str:
    """풀이 대상 한 줄(12/25 정오님: 테마운 위에 이름·생년월일시). 예) 정오 · 남성 · 1974년 3월 15일(양력) · 오전 8시 30분"""
    gender = {'male': '남성', 'female': '여성'}.get(basis.get('gender'), '')
    calendar = {'lunar': '음력', 'leap': '음력 윤달'}.get(basis.get('calendar_type'), '양력')
    day = f"{basis.get('birth_year')}년 {basis.get('birth_month')}월 {basis.get('birth_day')}일({calendar})"
    hour, minute, sijin = basis.get('birth_hour'), basis.get('birth_minute'), basis.get('sijin_index')
    if isinstance(hour, int) and 0 <= hour <= 23:
        clock = f"{'오전' if hour < 12 else '오후'} {hour % 12 or 12}시" + (f" {minute}분" if isinstance(minute, int) and minute else "")
    elif isinstance(sijin, int) and 0 <= sijin < 12:
        clock = SIJIN_NAMES[sijin]
    else:
        clock = '태어난 시 모름'
    return ' · '.join(x for x in (basis.get('name') or '회원', gender, day, clock) if x)


def _kst_today():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()


def _annual_sale_year(today=None):
    """지금 파는 올해운세의 해. 12월부터는 다음 해 풀이를 판다(11/23 정오님 결정)."""
    today = today or _kst_today()
    return today.year + 1 if today.month == 12 else today.year


def _owned_for_current_saju(user_id, report_key, user):
    """지금 저장된 사주로 산 report_key 풀이. 없으면 None. 올해운세는 해마다 따로 사므로 지금 파는 해의 것만 본다."""
    current = _saju_key(user)
    year = _annual_sale_year() if report_key == 'sinnian' else None
    return next((r for r in bring_reports_up_to_date(user_id)
                 if r.get('report_key') == report_key and r.get('saju_key') == current
                 and (year is None or r.get('report_year') == year)), None)


def _birth_input_from_user(user: Dict[str, Any], name: str) -> BirthInput:
    clock = _birth_clock(user.get("sijin_index", -1), user.get("birth_hour"), user.get("birth_minute"))
    calendar_type = "lunar" if user["calendar_type"] in {"lunar", "leap"} else "solar"
    return BirthInput(
        name=name or "회원",
        gender=user["gender"],
        birth_date=date(user["birth_year"], user["birth_month"], user["birth_day"]),
        calendar_type=calendar_type,
        is_leap_month=user["calendar_type"] == "leap",
        birth_time=clock,
        time_unknown=clock is None,
    )


def _element_composition_percent(core) -> Dict[str, float]:
    """Describe visible stems plus role-weighted hidden stems, not strength."""

    counts = {key: 0 for key in _ELEMENT_KEY.values()}
    for pillar_name, pillar in core.natal_facts.pillars.items():
        if pillar is None:
            continue
        # 드러난 천간 한 글자 = 1칸
        counts[_ELEMENT_KEY[pillar.stem_element]] += 1
        # 지지 한 글자 = 1칸. 그 안을 해당 지장간 비중으로 나눈다.
        hidden = core.natal_facts.hidden_stems.get(pillar_name)
        branch_weights = _HIDDEN_STEM_COMPOSITION_WEIGHTS[pillar.branch]
        for item in hidden.stems if hidden else []:
            counts[_ELEMENT_KEY[item.element]] += branch_weights[item.role.value]
    total = sum(counts.values())
    if not total:
        return {key: 0 for key in counts}
    values = {key: round(count / total * 100, 1) for key, count in counts.items()}
    drift = round(100 - sum(values.values()), 1)
    if drift:
        strongest = max(values, key=values.get)
        values[strongest] = round(values[strongest] + drift, 1)
    return values


def _pillar_detail(core, pillar_name: str) -> Dict[str, Any]:
    pillar = core.natal_facts.pillars.get(pillar_name)
    if pillar is None:
        return {"cg": "", "cg_elem": "", "jj": "", "jj_elem": "", "jijanggan": []}
    return {
        "cg": GAN_KO[pillar.stem],
        "cg_elem": _ELEMENT_KEY[pillar.stem_element],
        "jj": ZHI_KO[pillar.branch],
        "jj_elem": _ELEMENT_KEY[pillar.branch_element],
        # 화면 순서: 여기 → 중기 → 정기 (국내 만세력 방식, 2026-11-04). 계산은 hidden 표 그대로.
        "jijanggan": [
            {"char": GAN_KO[h["stem"]], "elem": _ELEMENT_KEY[GAN_WUXING[h["stem"]]], "main": h["main"]}
            if h["stem"] else {"char": "", "elem": "", "main": False, "gap": True}
            for h in display_hidden_stems(pillar.branch)
        ],
    }


def _day_master_fields(core) -> Dict[str, Any]:
    pillar = core.natal_facts.pillars.get("day")
    if pillar is None:
        return {"day_stem": "", "day_stem_ko": "", "day_stem_elem": "", "day_master_label": ""}
    return {
        "day_stem": pillar.stem,
        "day_stem_ko": GAN_KO[pillar.stem],
        "day_stem_elem": _ELEMENT_KEY[pillar.stem_element],
        "day_master_label": DAY_MASTER_ROWS.get(pillar.stem, {}).get("label", ""),
    }


def _daeyun_phase(current_cycle: Dict[str, Any] | None) -> Dict[str, Any]:
    index = (current_cycle or {}).get("index")
    if index is None:
        phase = "대운 시작 전"
    elif index <= 2:
        phase = "초년기"
    elif index <= 4:
        phase = "청년기"
    elif index <= 7:
        phase = "중장년기"
    else:
        phase = "말년기"
    return {
        "name": phase,
        "cycle": (current_cycle or {}).get("pillar", {}).get("ganji"),
        "age_range": (
            f'{current_cycle["start_age"]}~{current_cycle["end_age"]}세'
            if current_cycle else None
        ),
    }

ELEM_MAP = {
    "갑": "wood", "을": "wood", "인": "wood", "묘": "wood",
    "병": "fire", "정": "fire", "사": "fire", "오": "fire",
    "무": "earth", "기": "earth", "진": "earth", "술": "earth", "축": "earth", "미": "earth",
    "경": "metal", "신": "metal", "유": "metal",
    "임": "water", "계": "water", "자": "water", "해": "water"
}


def calculate_biorhythm(birth_year: int, birth_month: int, birth_day: int, target_date=None):
    """바이오리듬 (2026-11-04 정오님 결정: 일반 바이오리듬 앱의 표현에 맞춤).

    값이 + 면 고조기, - 면 저조기. 곡선이 0을 지나는 날(반 주기마다 하루)은 요주의일.
    예전에는 ±50 안쪽을 '안정기'라 불렀는데, 관례상 0 근처는 오히려 리듬이 바뀌는 불안정한 날이라 반대였다.
    """
    import math
    today = target_date or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
    days_lived = (today - datetime.date(birth_year, birth_month, birth_day)).days

    def status(value, period):
        # 0을 지나는 날 하루만: 0인 날, 또는 어제와 오늘 사이에 0을 지났으면 오늘(부호가 바뀐 첫날)
        half = period / 2
        crossed = math.floor(days_lived / half) * half          # 오늘 이하에서 가장 가까운 0 지점
        if days_lived - crossed < 1:
            return "요주의일"
        return "고조기" if value > 0 else "저조기"

    result = {"days_lived": days_lived}
    for key, period in (("physical", 23), ("emotional", 28), ("intellectual", 33)):
        value = round(math.sin(2 * math.pi * days_lived / period) * 100)
        result[key] = {"val": value, "status": status(value, period)}
    # One short interpretation combines all three phases without repeating
    # the numeric legend or treating the curves as measured human abilities.
    labels = (("physical", "신체"), ("emotional", "감성"), ("intellectual", "지성"))
    groups = []
    for phase in ("고조기", "저조기", "요주의일"):
        names = [label for key, label in labels if result[key]["status"] == phase]
        if names:
            groups.append(f"{josa('·'.join(names), '은/는')} {phase}")
    critical = tuple(key for key, _ in labels if result[key]["status"] == "요주의일")
    low = tuple(key for key, _ in labels if result[key]["status"] == "저조기")
    critical_advice = {
        ("physical",): "몸 쓰는 일은 서두르지 말고 한 박자 천천히 움직여 보세요.",
        ("emotional",): "기분이 쉽게 출렁이는 날이라, 중요한 대화는 한 번 쉬고 꺼내 보세요.",
        ("intellectual",): "판단이 흔들리기 쉬운 날이라, 중요한 결정은 한 번 더 확인하세요.",
    }
    advice = {
        (): "하고 싶은 일 하나를 골라, 평소의 페이스로 가볍게 시작해 보세요.",
        ("physical",): "몸은 쉬엄쉬엄 움직이고, 대화나 생각을 정리하는 데 시간을 써 보세요.",
        ("emotional",): "활동은 평소대로 이어가되, 대화에서는 잠깐 여유를 두세요.",
        ("intellectual",): "활동과 대화를 즐기되, 중요한 내용은 짧게 메모해 보세요.",
        ("physical", "emotional"): "조용히 생각을 정리하면서, 몸과 마음에 쉴 틈을 주세요.",
        ("physical", "intellectual"): "편안한 대화로 하루를 채우고, 할 일은 하나씩 나눠 보세요.",
        ("emotional", "intellectual"): "가볍게 움직이며 기분을 환기하고, 중요한 일은 하나씩 정리해 보세요.",
        ("physical", "emotional", "intellectual"): "오늘은 속도를 조금 늦추고, 꼭 필요한 일부터 차분히 해보세요.",
    }
    if len(critical) == 1:
        tip = critical_advice[critical]
    elif critical:
        tip = "리듬이 바뀌는 날이 겹쳤으니, 새 일보다 하던 일을 차분히 마무리해 보세요."
    else:
        tip = advice[low]
    result["overall_summary"] = ', '.join(groups) + "입니다. " + tip
    return result

def with_wa_gwa(word: str):
    return josa(word, "과/와")

def _public_saju(saju_res):
    """daily_fortune.evidence_summary(풀이 근거, 약 8KB)는 화면이 읽지 않는 디버깅용 값이다.
    공개 응답에서는 빼고, 서버 환경변수 DALHA_ENABLE_DEBUG_ENDPOINTS=1 일 때만 그대로 내보낸다."""
    daily = saju_res.get("daily_fortune") if isinstance(saju_res, dict) else None
    if os.getenv("DALHA_ENABLE_DEBUG_ENDPOINTS") == "1" or not isinstance(daily, dict) or "evidence_summary" not in daily:
        return saju_res
    return {**saju_res, "daily_fortune": {k: v for k, v in daily.items() if k != "evidence_summary"}}


def get_saju_pillars_and_analysis(name: str, gender: str, y: int, m: int, d: int, cal_type: str, sijin: int, menu_account_id: str | None = None, weather_profile: dict | None = None, birth_hour: int | None = None, birth_minute: int | None = None):
    backend_calendar_type = "lunar" if cal_type in ["lunar", "leap"] else "solar"
    backend_is_leap = (cal_type == "leap")
    birth_clock = _birth_clock(sijin, birth_hour, birth_minute)

    kst_now = datetime.datetime.now(
        datetime.timezone(datetime.timedelta(hours=9))
    )
    today_date = kst_now.date()
    birth_input = BirthInput(
        name=name or "회원",
        gender=gender,
        birth_date=date(y, m, d),
        calendar_type=backend_calendar_type,
        is_leap_month=backend_is_leap,
        birth_time=birth_clock,
        time_unknown=birth_clock is None,
    )
    core = calculate_myeongri_core(birth_input, target_date=today_date)

    elements_weight = _element_composition_percent(core)
    singang_label = _STRENGTH_LABEL.get(
        core.synthesis.strength_state,
        "강약 판정 보류",
    )
    time_text = _birth_time_text(sijin, birth_hour, birth_minute)
    gender_text = "남성" if gender == "male" else "여성"
    profile_detail = f"{y}년 {m}월 {d}일 · {time_text} · {gender_text}"

    current_age = datetime.date.today().year - y + 1

    today_fortune = build_daily_fortune(
        core,
        name,
        today_date,
        current_hour=kst_now.hour,
        account_key=menu_account_id,
        include_menu=True,   # 신규 daily_menu 큐레이션(menu_curation 3모드). 구버전 meal_sets 경로는 더 이상 쓰지 않는다.
    )
    # 오늘의 행운 색 두 개는 fashion_v2/daily_colors.todays_lucky_tones 한 곳에서만 정한다(2026-10-30).
    lucky = todays_lucky_tones(core, today_fortune, today_date.toordinal(), y * 372 + m * 31 + d)
    # 어제 행운 색 오행(연결 문구용). 어제 일진·통관만 필요해서 하루치 운세 전체는 만들지 않는다.
    yesterday = today_date - datetime.timedelta(days=1)
    core_prev = calculate_myeongri_core(birth_input, target_date=yesterday)
    prev_lucky = todays_lucky_tones(
        core_prev, {"tongguan": tongguan_day(core_prev, core_prev.timing.daily["pillar"]["ganji"][1])},
        yesterday.toordinal(), yesterday.year * 372 + yesterday.month * 31 + yesterday.day)
    continuation = continuation_caption(prev_lucky, lucky, today_date.toordinal())
    fashion_element, today_element = lucky["fashion_element"], lucky["today_element"]
    fashion_color_basis = lucky["basis"]

    current_month = today_date.month

    if current_month in [3, 4, 5]:
        outfit_season = "spring"
    elif current_month in [6, 7, 8]:
        outfit_season = "summer"
    elif current_month in [9, 10, 11]:
        outfit_season = "autumn"
    else:
        outfit_season = "winter"

    solar_birth = datetime.date.fromisoformat(core.natal_facts.calendar["solar_date"])
    style_age = today_date.year - solar_birth.year - (
        (today_date.month, today_date.day) < (solar_birth.month, solar_birth.day)
    )

    tone_a, tone_b, element_a, tongguan = lucky["tone_a"], lucky["tone_b"], lucky["element_a"], lucky["tongguan"]
    color_a, color_b = outfit_color(tone_a), outfit_color(tone_b)
    outfit_tpo = "casual"

    result = {
        "user_name": name,
        "birth_summary": profile_detail,
        "saju_profile_detail": profile_detail,
        "current_age": current_age,
        "biorhythm": calculate_biorhythm(*map(int, core.natal_facts.calendar["solar_date"].split("-")), target_date=today_date),
        "saju_data": {
            "singang_label": singang_label,
            "strength_summary": _strength_summary(core),
            "pillars_detail": {
                "year": _pillar_detail(core, "year"),
                "month": _pillar_detail(core, "month"),
                "day": _pillar_detail(core, "day"),
                "hour": _pillar_detail(core, "hour"),
            },
            "elements": elements_weight,
            "elements_note": (
                "오행 비율은 천간과 지장간(地藏干)의 본기·중기·여기 비중을 합산한 값입니다."
                if birth_clock else
                "오행 비율은 생시를 제외한 여섯 글자에서 천간과 지장간(地藏干)의 비중을 합산한 값입니다."
            ),
            "daeyun_phase": _daeyun_phase(core.timing.luck_cycle.get("current")),
            # 2027-01-01 정오님: '나의 사주' 머리 "곧게 뻗은 큰 나무로 태어났어요" — 평생운세 첫 줄과 같은 일간 그림 이름(무료로 보여 줌)
            **_day_master_fields(core),
        },
        "daily_fortune": {
            **today_fortune,
            "weather_outfit": weather_api_payload(weather_profile),
            "daily_palette": {
                "theme": f"{fashion_element}{today_element} 착장색",
                "mood_desc": f"{with_wa_gwa(tone_a['name'])} {josa(tone_b['name'], '으로/로')} 오늘의 의상 컬러를 조합해 보세요.",
                "mode": "harmony",
                "style_mood": outfit_tpo,
                "mood_tag": "캐주얼",
                "top": palette_color(tone_a),
                "bottom": palette_color(tone_b),
                "point": None
            },
            "lucky_colors": [tone_a["name"], tone_b["name"]],
        }
    }

    result["daily_fortune"]["style_palettes"] = build_style_contexts(
        palette_color(tone_a), palette_color(tone_b), gender, result["daily_fortune"]["daily_palette"],
        fashion_element, user_name=name, age=style_age, season=outfit_season)
    fashion_color_basis = {**fashion_color_basis, "color_source": "element_wear_palette"}
    complete_weather = weather_profile and all(key in weather_profile for key in (
        "thermal_band", "thermal_label", "daytime_apparent_high",
        "evening_apparent_low", "carry_light_outer", "rainy", "guidance",
        "base_layer", "catalog_season_hint", "avoid_suede",
    ))
    selected_weather = (
        weather_profile
        if complete_weather
        else None
    )
    result["daily_fortune"]["weather_outfit"]["template_applied"] = bool(selected_weather)
    legacy_fashion = build_svg_catalog_contexts(
        gender,
        outfit_season,
        color_a,
        color_b,
        weather_profile=selected_weather,
        age=style_age,
    )
    fashion_v2, selector_diagnostics = connect_selector(
        legacy_fashion,
        user_id=menu_account_id,
        gender=gender,
        age=style_age,
        calendar_season=outfit_season,
        colors=(color_a, color_b),
        weather_profile=selected_weather,
    )
    result["daily_fortune"]["fashion_v2"] = fashion_v2
    if selector_diagnostics.get("status") != "off":
        result["daily_fortune"]["fashion_selector"] = selector_diagnostics
    if selector_diagnostics.get("status") == "applied":
        guidance = selected_guidance(selected_weather, fashion_v2)
        if guidance is not None:
            result["daily_fortune"]["weather_outfit"]["guidance"] = guidance
        result["daily_fortune"]["weather_outfit"]["selector_applied"] = True
    if look_engine.enabled(menu_account_id):   # 새 코디 엔진(겨울). 12/29 전체 공개. 값이 있으면 오늘 탭 카드가 '오늘의 코디'로 바뀐다.
        try:
            codi_looks = look_engine.build_codi_looks(
                gender, style_age, tone_a, tone_b, today_date, f"{y}-{m}-{d}-{gender}", selected_weather)
        except Exception:
            logging.getLogger(__name__).exception("codi looks failed")
            codi_looks = None
        if codi_looks:
            result["daily_fortune"]["codi_looks"] = codi_looks
    result["daily_fortune"]["fashion_color_basis"] = fashion_color_basis
    result["daily_fortune"]["outfit"] = _outfit_tracks_from_look(
        result["daily_fortune"]["fashion_v2"], result["daily_fortune"]["outfit"])
    if tongguan and result["daily_fortune"]["outfit"].get("basic"):
        # 문구는 짧게(정오님 원칙): 한 줄.
        result["daily_fortune"]["outfit"]["caption"] = (
            f"부딪히는 기운을 잇는 {result['daily_fortune']['outfit']['basic']['color']} 톤이에요.")
        result["daily_fortune"]["outfit"]["tongguan"] = tongguan
    # 2026-10-29 정오님: 코디 지식서가 갖춰질 때까지 화면에는 '오늘의 행운 색' 두 개만 보여 준다.
    result["daily_fortune"]["lucky_color_cards"] = _lucky_color_cards(
        (tone_a, element_a), (tone_b, today_element), tongguan, continuation)
    return result


_ELEMENT_LABEL = {"木": "목(木)", "火": "화(火)", "土": "토(土)", "金": "금(金)", "水": "수(水)"}


def _lucky_color_cards(first, second, tongguan, continuation=""):
    """오늘의 행운 색 두 개. 같이 입으라는 조합이 아니라 각각 오늘의 기운을 채우는 색이다."""
    cards = []
    for tone, element in (first, second):
        label = _ELEMENT_LABEL.get(element, "")
        cards.append(dict(name=tone["name"], hex=tone["hex"], element=element,
                          text=f"{label}의 기운" if label else "오늘의 기운"))
    caption = ""
    if tongguan:
        caption = f"오늘은 부딪히는 두 기운이 있어요. {josa(cards[0]['name'], '이/가')} 둘 사이를 이어 줘요."
    if continuation:   # 어제와 같은 칸의 오행이 같으면 추천 사유 맨 앞에 연결 문구
        caption = f"{continuation} {caption}".strip()
    return dict(caption=caption, colors=cards)


_POINT_SLOTS = {"tie", "bag", "accessory", "shoes"}
def _outfit_tracks_from_look(fashion_v2: Dict[str, Any], fallback: Dict[str, Any]) -> Dict[str, Any]:
    """홈 '베이직/포인트' 카드를 '오늘의 코디 보기' 추천 1과 같은 색으로 맞춘다.

    베이직 = 옷(아우터·상의·하의)에 실제로 놓인 색, 포인트 = 소품(넥타이·가방·머플러·신발)에 놓인 색.
    소품 자리를 못 찾은 색은 '소품 하나로 더해 보세요'로 안내한다. 코디가 없으면 기존 카드를 그대로 쓴다.
    """
    try:
        look = fashion_v2["casual"]["looks"][0]
    except (KeyError, IndexError, TypeError):
        return fallback
    strategy = look.get("color_strategy", {})
    placements = strategy.get("placements", {})
    items = look.get("items", [])

    def label_for(placement):
        index = (placement.get("indexes") or [None])[0]
        return items[index]["label"] if index is not None and index < len(items) else ""

    garment = [(r, p) for r, p in placements.items() if p.get("slot") not in _POINT_SLOTS]
    small = [(r, p) for r, p in placements.items() if p.get("slot") in _POINT_SLOTS]
    unresolved = strategy.get("unresolved", [])
    if not garment:
        return fallback
    basic_role, basic = garment[0]
    if small:
        _, point = small[0]
        point_track = dict(label="포인트", color=point["name"], hex=point["hex"],
                           text=f"포인트는 {point['name']} {label_for(point)} 하나로.")
    elif unresolved:
        point = unresolved[0]
        point_track = dict(label="포인트", color=point["name"], hex=point["hex"],
                           text=f"포인트는 {point['name']}빛 소품 하나로.")
    elif len(garment) > 1:
        _, point = garment[1]
        point_track = dict(label="포인트", color=point["name"], hex=point["hex"],
                           text=f"{josa(point['name'] + ' ' + label_for(point), '으로/로')} 분위기를 더해요.")
    else:
        return fallback
    return dict(
        element=fallback.get("element"),
        caption=fallback.get("caption", ""),
        source="fashion_v2_recommendation_1",
        basic=dict(label="베이직", color=basic["name"], hex=basic["hex"],
                   text=f"{josa(basic['name'] + ' ' + label_for(basic), '으로/로')} 중심을 잡아요."),
        point=point_track,
    )


# --- Detailed Report Generator Engine ---
# 나이에 맞지 않는 풀이(11/23 점검: 7살에게 '배우자 자리'·'월급', 갓난아기에게 '재테크').
# 풀이 은행을 나이별로 다시 쓰는 대신, 어린 나이라는 점과 읽는 법을 맨 위 한 줄로 먼저 알린다.
AGE_NOTE_KEYS = ('daewoon', 'sinnian', 'business', 'venture', 'love', 'wealth', 'family')
AGE_NOTE_CHILD = "{name}님은 아직 어린 나이예요. 일·돈·사랑 이야기는 어른이 되어 펼쳐질 모습으로, 지금은 타고난 기질을 먼저 봐 주세요."
AGE_NOTE_TEEN = "{name}님은 아직 자라는 나이예요. 일·돈·사랑 이야기는 어른이 되어 만날 모습으로 읽어 주세요."


def _age_note(report_key, user, user_name, year=None):
    """어린이(12세 이하)·청소년(13~18세)에게 붙이는 안내 한 줄. 나이는 연 나이(읽는 해 − 태어난 해)."""
    if report_key not in AGE_NOTE_KEYS or not user or not user.get('birth_year'):
        return ''
    age = (year or _kst_today().year) - int(user['birth_year'])
    template = AGE_NOTE_CHILD if age <= 12 else AGE_NOTE_TEEN if age <= 18 else ''
    return template.format(name=user_name or '회원')


def generate_detailed_report(
    report_key: str,
    sub_option: str,
    partner_name: str,
    relation: str,
    user_name: str,
    user: Optional[Dict[str, Any]] = None,
    partner: Optional[Dict[str, Any]] = None,
    report_year: Optional[int] = None,
    is_unlocked: bool = False,
) -> Dict[str, str]:
    """풀이를 만들고, 어린 나이면 맨 위에 읽는 법 한 줄을 붙인다."""
    report = _build_detailed_report(report_key, sub_option, partner_name, relation, user_name,
                                    user=user, partner=partner, report_year=report_year, is_unlocked=is_unlocked)
    note = _age_note(report_key, user, user_name, report_year)
    if note and isinstance(report.get('content'), str) and report['content'].startswith('<'):
        import html as _html
        head, sep, rest = report['content'].partition('>')
        report = dict(report, content=f'{head}{sep}<p class="reading-age-note">{_html.escape(note)}</p>{rest}')
    return report


def _build_detailed_report(
    report_key: str,
    sub_option: str,
    partner_name: str,
    relation: str,
    user_name: str,
    user: Optional[Dict[str, Any]] = None,
    partner: Optional[Dict[str, Any]] = None,
    report_year: Optional[int] = None,
    is_unlocked: bool = False,
) -> Dict[str, str]:
    """is_unlocked 는 서버가 결제 기록에서 계산한 값만 넘긴다. 4단 구조 리포트에만 전달된다."""
    tier = report_access.builder_kwargs(report_key, is_unlocked)
    if report_key == "sinnian":
        if not user:
            raise ValueError("올해 운세 생성에 사용자 사주 정보가 필요합니다.")
        kst_today = _kst_today()
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=kst_today,
        )
        return build_annual_overall_report(core, user_name, report_year or kst_today.year)
    elif report_key == "gunghap":
        if not user or not partner:
            raise ValueError("궁합 생성에 두 사람의 사주 정보가 필요합니다.")
        kst_today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).date()
        user_core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name), target_date=kst_today
        )
        partner_core = calculate_myeongri_core(
            _birth_input_from_user(partner, partner_name), target_date=kst_today
        )
        return build_compatibility_report(
            user_core, partner_core, user_name, partner_name, relation
        )
    elif report_key == "daewoon":
        if not user:
            raise ValueError("평생운세 생성에 사용자 사주 정보가 필요합니다.")
        kst_today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).date()
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=kst_today,
        )
        return build_lifetime_overall_report(core, user_name)
    elif report_key == "wealth":
        if not user:
            raise ValueError("평생 재물운 생성에 사용자 사주 정보가 필요합니다.")
        kst_today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).date()
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=kst_today,
        )
        return build_lifetime_wealth_report(core, user_name, **tier)
    elif report_key == "business":
        if not user:
            raise ValueError("평생 직업운 생성에 사용자 사주 정보가 필요합니다.")
        kst_today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).date()
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=kst_today,
        )
        return build_lifetime_career_report(core, user_name, sub_option, **tier)
    elif report_key == "love":
        if not user:
            raise ValueError("평생 애정·관계운 생성에 사용자 사주 정보가 필요합니다.")
        kst_today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).date()
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=kst_today,
        )
        return build_lifetime_love_report(core, user_name, sub_option, **tier)
    elif report_key == "health":
        if not user:
            raise ValueError("평생 건강 생활흐름 생성에 사용자 사주 정보가 필요합니다.")
        kst_today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).date()
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=kst_today,
        )
        return build_lifetime_health_report(core, user_name, **tier)
    elif report_key == "study":
        if not user:
            raise ValueError("평생 학업·시험운 생성에 사용자 사주 정보가 필요합니다.")
        kst_today = datetime.datetime.now(
            datetime.timezone(datetime.timedelta(hours=9))
        ).date()
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=kst_today,
        )
        return build_lifetime_study_report(core, user_name, **tier)
    elif report_key == "venture":
        if not user:
            raise ValueError("사업운 생성에 사용자 사주 정보가 필요합니다.")
        from app.engine.services.venture import build_venture_report
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=_kst_today(),
        )
        return build_venture_report(core, user_name, **tier)
    elif report_key == "family":
        if not user:
            raise ValueError("부모·형제운 생성에 사용자 사주 정보가 필요합니다.")
        from app.engine.services.family import build_family_report
        core = calculate_myeongri_core(
            _birth_input_from_user(user, user_name),
            target_date=_kst_today(),
        )
        return build_family_report(core, user_name, **tier)
    raise ValueError(f"지원하지 않는 리포트입니다: {report_key}")

# --- API Endpoints ---
def _profile_from_kakao_request(req: KakaoAuthRequest) -> Optional[Dict[str, Any]]:
    """Preserve partial consented fields; provider data still needs confirmation."""
    year = month = day = None
    try:
        if req.birthyear and len(req.birthyear) == 4 and req.birthyear.isdigit():
            candidate = int(req.birthyear)
            if 1900 <= candidate <= date.today().year:
                year = candidate
        if req.birthday and len(req.birthday) == 4 and req.birthday.isdigit():
            month, day = int(req.birthday[:2]), int(req.birthday[2:])
            if (req.birthday_type or 'SOLAR').upper() in {'LUNAR','LEAP'}:
                if not (1 <= month <= 12 and 1 <= day <= 30):
                    raise ValueError()
            else:
                date(year or 2000, month, day)
    except (TypeError, ValueError):
        month = day = None
    calendar_type = {
        "SOLAR": "solar", "LUNAR": "lunar", "LEAP": "leap",
    }.get((req.birthday_type or "SOLAR").upper(), "solar")
    if calendar_type == 'lunar' and req.is_leap_month:
        calendar_type = 'leap'
    sijin_index = req.sijin_index if req.sijin_index is not None else -1
    if not -1 <= sijin_index <= 11:
        sijin_index = -1
    has_clock = _valid_clock(req.birth_hour, req.birth_minute)
    if has_clock:
        sijin_index = _sijin_from_clock(req.birth_hour, req.birth_minute)
    return {
        "name": (req.name or "").strip(),
        "gender": req.gender if req.gender in {"male", "female"} else None,
        "birth_year": year,
        "birth_month": month,
        "birth_day": day,
        "calendar_type": calendar_type,
        "sijin_index": sijin_index,
        "birth_hour": req.birth_hour if has_clock else None,
        "birth_minute": req.birth_minute if has_clock else None,
        "profile_complete": bool(req.profile_source == 'saved' and year and month and day
                                 and req.name and req.gender in {'male','female'}
                                 and (req.sijin_index is not None or has_clock)),
    }


def _verified_kakao_request(req):
    # Saved-profile resumes are internal or session-authorized by the HTTP boundary.
    if req.profile_source != 'kakao':
        return req
    if not req.access_token:
        raise HTTPException(status_code=401, detail='카카오 로그인을 다시 진행해 주세요.')
    import json
    from urllib.request import Request, urlopen
    try:
        request = Request('https://kapi.kakao.com/v2/user/me',
                          headers={'Authorization':'Bearer '+req.access_token})
        with urlopen(request, timeout=8) as response:
            data = json.load(response)
        if str(data.get('id')) != req.kakao_id:
            raise ValueError('identity mismatch')
        account = data.get('kakao_account') or {}
    except Exception:
        raise HTTPException(status_code=401, detail='다시 로그인해 주세요.') from None
    def shared(key):
        return None if account.get(key+'_needs_agreement') else account.get(key)
    return req.model_copy(update=dict(name=shared('name'), gender=shared('gender'),
        birthyear=shared('birthyear'), birthday=shared('birthday'),
        birthday_type=account.get('birthday_type'), is_leap_month=bool(account.get('is_leap_month')),
        sijin_index=None, birth_hour=None, birth_minute=None, access_token=None))



def _public_profile(user: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "name": user.get("name", ""),
        "gender": user.get("gender", "male"),
        "birth_year": user.get("birth_year"),
        "birth_month": user.get("birth_month"),
        "birth_day": user.get("birth_day"),
        "calendar_type": user.get("calendar_type", "solar"),
        "sijin_index": user.get("sijin_index", -1),
        "birth_hour": user.get("birth_hour"),
        "birth_minute": user.get("birth_minute"),
        "profile_complete": bool(user.get("profile_complete")),
    }


@app.on_event('startup')
def initialize_menu_storage():
    try:
        menu_store.initialize()
        initialize_outfit_storage()
    except menu_store.StorageUnavailable:
        pass  # Other sections stay usable; menu writes explicitly return 503.


def _forget_cached_account(user_id):
    users_db.pop(user_id, None)
    reports_db.pop(user_id, None)


@app.on_event('startup')
def start_withdrawal_sweeper():
    # 탈퇴 신청 7일이 지난 계정을 한 시간마다 정리한다.
    account_withdrawal.start_sweeper(on_purged=_forget_cached_account)


class MealFeedbackRequest(BaseModel):
    token: str = Field(min_length=32, max_length=128)
    liked: Optional[bool] = None


@app.post("/api/menu/feedback")
def menu_feedback(req: MealFeedbackRequest):
    from app.engine.services.meal_feedback import update
    try:
        return update(req.token, liked=req.liked, seen=req.liked is None)
    except KeyError:
        raise HTTPException(status_code=404, detail="식단을 다시 불러와 주세요.")


def _withdrawal_pending(user_id):
    try:
        return account_withdrawal.pending(user_id)
    except account_withdrawal.StorageUnavailable:
        raise HTTPException(status_code=503, detail='회원 정보를 불러오지 못했어요. 다시 시도해 주세요.')


@app.post("/api/auth/kakao")
def auth_kakao(req: KakaoAuthRequest, response: Response = None, request: Request = None):
    req = _verified_kakao_request(req)
    user_id = f"user_{req.kakao_id}"
    incoming_profile = _profile_from_kakao_request(req)
    try:
        saved = account_store.load(user_id)
    except account_store.StorageUnavailable:
        raise HTTPException(status_code=503, detail='회원 정보를 불러오지 못했어요. 다시 시도해 주세요.')

    if user_id not in users_db:
        users_db[user_id] = {
            "user_id": user_id,
            "kakao_id": req.kakao_id,
            "name": (req.name or "").strip(),
            "gender": req.gender if req.gender in {"male", "female"} else None,
            "birth_year": None,
            "birth_month": None,
            "birth_day": None,
            "calendar_type": "solar",
            "sijin_index": -1,
            "birth_hour": None,
            "birth_minute": None,
            "profile_complete": False,
            "coin": wallet_store.SIGNUP_GIFT_COINS,
        }
        reports_db[user_id] = []

    wardrobe = _wardrobe_response(user_id)
    user = users_db[user_id]
    if saved and saved['confirmed']:
        user.update(saved['profile'], profile_complete=True)
    elif incoming_profile and any(incoming_profile.get(k) for k in ('name','birth_year','birth_month')):
        if saved:
            user.update(saved['profile'])
        user.update({k:v for k,v in incoming_profile.items() if v is not None and v != ''})
        try:
            account_store.save(user_id, _public_profile(user), confirmed=user['profile_complete'])
        except account_store.StorageUnavailable:
            raise HTTPException(status_code=503, detail='회원 정보를 저장하지 못했어요. 다시 시도해 주세요.')
    elif saved:
        user.update(saved['profile'], profile_complete=saved['confirmed'])

    try:
        if not saved:
            account_store.save(user_id, _public_profile(user), confirmed=user['profile_complete'])
        assets = wallet_store.load(user_id, initial_balance=wallet_store.SIGNUP_GIFT_COINS, initial_reports=[])   # 12/10: 캐시로 되살리지 않음
        user['coin'] = assets['balance']
        reports_db[user_id] = assets['reports']
        if response is not None and req.profile_source == 'kakao':
            token = session_store.issue(user_id)
            if request is not None:
                session_store.revoke(request.cookies.get(session_store.COOKIE))
            _set_session_cookie(request, response, token)
    except account_store.StorageUnavailable:
        raise HTTPException(status_code=503, detail='회원 정보를 저장하지 못했어요. 다시 시도해 주세요.')

    has_profile = bool(user.get("profile_complete"))
    if has_profile:
        saju_res = get_saju_pillars_and_analysis(
            user["name"], user["gender"], user["birth_year"],
            user["birth_month"], user["birth_day"], user["calendar_type"],
            user["sijin_index"], menu_account_id=user_id,
            weather_profile=gyeongju_weather_cache.get(),
            birth_hour=user.get("birth_hour"), birth_minute=user.get("birth_minute"),
        )
        return {
            "status": "existing_user",
            "user_id": user_id,
            "coin_balance": user["coin"],
            "unlocked_reports": client_reports(user_id),
            "annual_sale_year": _annual_sale_year(),
            **wardrobe,
            "saju_analysis": _public_saju(saju_res),
            "profile": _public_profile(user),
            "tarot_state": tarot_service.get_state(user_id),
            "withdrawal_pending": _withdrawal_pending(user_id),
            "is_tester": _is_tester(user_id),
        }
    return {
        "status": "new_user",
        "user_id": user_id,
        "coin_balance": user["coin"],
        "kakao_prefill": _public_profile(user),
        "withdrawal_pending": _withdrawal_pending(user_id),
        "is_tester": _is_tester(user_id),
        **wardrobe,
    }

@app.get('/api/auth/session')
def resume_account(request: Request, response: Response):
    result = auth_kakao(KakaoAuthRequest(kakao_id=request.state.account_id[5:]))
    token = request.cookies.get(session_store.COOKIE)
    try:
        if session_store.extend(token):   # 30일 안에 한 번이라도 열면 로그인이 풀리지 않는다
            _set_session_cookie(request, response, token)
    except account_store.StorageUnavailable:
        pass   # 늘리지 못해도 남은 기간 동안은 그대로 쓴다
    return result


def _set_session_cookie(request, response, token):
    secure = bool(os.getenv('RENDER') or os.getenv('RENDER_SERVICE_ID') or
                  (request is not None and request.url.scheme == 'https'))
    response.set_cookie(session_store.COOKIE, token, max_age=session_store.TTL,
                        httponly=True, secure=secure, samesite='lax', path='/')


@app.post('/api/auth/logout')
def logout_account(request: Request, response: Response):
    session_store.revoke(request.cookies.get(session_store.COOKIE))
    response.delete_cookie(session_store.COOKIE, path='/')
    return {'status':'success'}


class WithdrawRequest(BaseModel):
    user_id: str
    confirm: bool = False


@app.post("/api/user/withdraw")
def withdraw_account(req: WithdrawRequest, request: Request, response: Response):
    if req.confirm is not True:
        raise HTTPException(status_code=422, detail='탈퇴 내용을 확인해 주세요.')
    try:
        state = account_withdrawal.request(req.user_id)
    except account_withdrawal.StorageUnavailable:
        raise HTTPException(status_code=503, detail='탈퇴 신청을 하지 못했어요. 다시 시도해 주세요.')
    session_store.revoke(request.cookies.get(session_store.COOKIE))
    response.delete_cookie(session_store.COOKIE, path='/')
    return {'status': 'success', **state}


@app.post("/api/user/test-reset")
def reset_test_account(req: WithdrawRequest, request: Request, response: Response):
    """12/10 테스트 계정 전용 '처음으로 만들기'. 계정 정보를 모두 지우고 로그아웃한다(되돌릴 수 없음)."""
    if not _is_tester(req.user_id):
        raise HTTPException(status_code=403, detail='테스트 계정에서만 쓸 수 있어요.')
    if req.confirm is not True:
        raise HTTPException(status_code=422, detail='지워지는 내용을 확인해 주세요.')
    # 12/10: 실서버에서 실패 원인을 알 수 있게, 테스트 계정에게만 단계·오류 종류(데이터·주소 없이)를 돌려준다.
    try:
        skipped = account_withdrawal.reset_now(req.user_id)
    except account_withdrawal.PurgeError as exc:
        raise HTTPException(status_code=500, detail=f'처음으로 만들지 못했어요. (단계 {exc.stage} · {exc.kind})')
    except account_withdrawal.StorageUnavailable:
        raise HTTPException(status_code=503, detail='처음으로 만들지 못했어요. 저장소에 연결하지 못했어요. (단계 storage)')
    except Exception as exc:
        logger.warning('tester reset failed (%s)', type(exc).__name__)
        raise HTTPException(status_code=500, detail=f'처음으로 만들지 못했어요. (단계 reset · {type(exc).__name__})')
    try:
        _forget_cached_account(req.user_id)
        session_store.revoke(request.cookies.get(session_store.COOKIE))
    except Exception as exc:   # 계정은 이미 지워졌다. 로그아웃 정리만 실패해도 성공으로 본다.
        logger.warning('tester reset cleanup (%s)', type(exc).__name__)
    response.delete_cookie(session_store.COOKIE, path='/')
    return {'status': 'success', 'skipped': skipped}


@app.post("/api/user/withdraw/cancel")
def cancel_withdrawal(req: WithdrawRequest):
    try:
        cancelled = account_withdrawal.cancel(req.user_id)
    except account_withdrawal.StorageUnavailable:
        raise HTTPException(status_code=503, detail='탈퇴를 취소하지 못했어요. 다시 시도해 주세요.')
    return {'status': 'success', 'cancelled': cancelled}


@app.post("/api/user/register-saju")
def register_saju(req: RegisterSajuRequest):
    if req.user_id not in users_db:
        raise HTTPException(status_code=401, detail='로그인 상태를 확인해 주세요.')
    if not req.name.strip():
        raise HTTPException(status_code=422, detail='이름을 입력해 주세요.')
    if len(req.name.strip()) > NAME_MAX:
        raise HTTPException(status_code=422, detail=f'이름은 {NAME_MAX}자까지 쓸 수 있어요.')
    if req.gender not in {'male','female'} or req.calendar_type not in {'solar','lunar','leap'} or not -1 <= req.sijin_index <= 11:
        raise HTTPException(status_code=422, detail='성별·달력·생시를 확인해 주세요.')
    if req.birth_hour is not None or req.birth_minute is not None:
        if not _valid_clock(req.birth_hour, req.birth_minute):
            raise HTTPException(status_code=422, detail='태어난 시·분을 확인해 주세요.')
        # 옛 users 표·화면 표시와의 호환을 위해 시진 번호도 함께 저장한다.
        req = req.model_copy(update={"sijin_index": _sijin_from_clock(req.birth_hour, req.birth_minute)})
    try:
        if not 1900 <= req.birth_year <= date.today().year:
            raise ValueError()
        if req.calendar_type == 'solar':
            if date(req.birth_year, req.birth_month, req.birth_day) > date.today():
                raise ValueError()
        elif not (1 <= req.birth_month <= 12 and 1 <= req.birth_day <= 30):
            raise ValueError()
    except ValueError:
        raise HTTPException(status_code=422, detail='생년월일을 확인해 주세요.')
    # Validate the converted lunar/solar input before persisting the profile.
    try:
        saju_res = get_saju_pillars_and_analysis(
            req.name, req.gender, req.birth_year, req.birth_month, req.birth_day,
            req.calendar_type, req.sijin_index, menu_account_id=req.user_id,
            weather_profile=gyeongju_weather_cache.get(),
            birth_hour=req.birth_hour, birth_minute=req.birth_minute)
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail='생년월일과 달력 구분을 확인해 주세요.')
    try:
        account_store.save(req.user_id, req.model_dump(exclude={'user_id'}), confirmed=True)
    except account_store.StorageUnavailable:
        raise HTTPException(status_code=503, detail='사주 정보를 저장하지 못했어요. 다시 시도해 주세요.')
    if req.user_id not in users_db:
        users_db[req.user_id] = {"coin": wallet_store.SIGNUP_GIFT_COINS}

    users_db[req.user_id].update({
        "name": req.name,
        "gender": req.gender,
        "birth_year": req.birth_year,
        "birth_month": req.birth_month,
        "birth_day": req.birth_day,
        "calendar_type": req.calendar_type,
        "sijin_index": req.sijin_index,
        "birth_hour": req.birth_hour,
        "birth_minute": req.birth_minute,
        "profile_complete": True,
    })

    return {
        "status": "success",
        "coin_balance": users_db[req.user_id]["coin"],
        "saju_analysis": _public_saju(saju_res),
        "profile": _public_profile(users_db[req.user_id]),
        # 사주가 바뀌면 산 풀이의 '지금 사주 것인지' 표시가 달라진다(풀이 본문은 산 사주 그대로).
        "unlocked_reports": client_reports(req.user_id),
        "annual_sale_year": _annual_sale_year(),
    }

def _wardrobe_response(user_id):
    try:
        return {"wardrobe_items": wardrobe_store.list_items(user_id)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except wardrobe_store.StorageUnavailable:
        # An unavailable database is not an empty wardrobe.
        return {"wardrobe_items": None, "wardrobe_error": "옷장을 불러오지 못했습니다. 잠시 후 다시 시도해 주세요."}


@app.post("/api/usage", include_in_schema=False)
async def usage(request: Request, response: Response, background: BackgroundTasks):
    """이용 기록 한 건. 무엇을 보내는지는 usage_log.EVENTS 가 정한다."""
    agent = request.headers.get('user-agent', '')
    if not usage_log.enabled() or usage_log.is_bot(agent):
        return {'on': False}
    if request.headers.get('x-dalha-request') != '1' or request.headers.get('sec-fetch-site') == 'cross-site':
        raise HTTPException(status_code=403, detail='허용되지 않은 요청입니다.')
    raw = await request.body()
    try:
        body = json.loads(raw) if len(raw) <= usage_log.MAX_BODY else None
    except ValueError:
        body = None
    props = usage_log.clean(body.get('event'), body.get('props')) if isinstance(body, dict) else None
    if props is None:
        raise HTTPException(status_code=422, detail='요청 형식을 확인해 주세요.')
    who = usage_log.visitor(request.cookies.get(usage_log.COOKIE)) or str(uuid.uuid4())
    response.set_cookie(usage_log.COOKIE, who, max_age=usage_log.COOKIE_TTL, httponly=True, secure=True, samesite='lax', path='/')
    background.add_task(_send_usage, request.cookies.get(session_store.COOKIE),
                        usage_log.payload(body['event'], props, who, body.get('session'), agent))
    return {'on': True}


def _send_usage(session_token, data):
    """테스트 계정이 누른 것은 통계에 넣지 않는다. 계정 정보는 여기서 확인만 하고 보내지 않는다."""
    try:
        if session_token and os.getenv('DALHA_TEST_USER_IDS') and _is_tester(session_store.resolve(session_token)):
            return
    except account_store.StorageUnavailable:
        pass
    usage_log.send(data)


@app.get("/api/legal")
def legal_status():
    """약관·개인정보처리방침이 공개됐는지. 빈칸이 남아 있으면 화면은 '준비 중'으로 둔다."""
    return {"ready": legal_docs.ready()}


@app.get("/privacy", include_in_schema=False)
@app.get("/terms", include_in_schema=False)
def legal_page(request: Request):
    from fastapi.responses import HTMLResponse
    if not legal_docs.ready():
        raise HTTPException(status_code=404, detail='아직 준비 중이에요.')
    return HTMLResponse(legal_docs.page(request.url.path.strip('/')))


@app.get("/api/version")
def deployed_version(response: Response):
    """어느 서버·어느 커밋이 응답하는지 확인용(개인정보 없음). Render 기본 환경변수를 읽는다."""
    response.headers["Cache-Control"] = "no-store"
    commit = os.getenv("RENDER_GIT_COMMIT", "")
    return {"commit": commit[:7] or "unknown",
            "service": os.getenv("RENDER_SERVICE_NAME", "unknown"),
            "instance": (os.getenv("RENDER_INSTANCE_ID") or "unknown")[-6:]}


@app.get("/api/fashion/weather")
def fashion_weather():
    """Korea-only rollout: fixed Gyeongju forecast, never browser GPS."""
    return weather_api_payload(gyeongju_weather_cache.get())


@app.get("/api/health/storage")
def storage_health():
    try:
        return {"status": "ok", "wardrobe": wardrobe_store.health(), "menus": menu_store.health(),
                "outfits": outfit_storage_health()}
    except wardrobe_store.StorageUnavailable:
        raise HTTPException(status_code=503, detail="Wardrobe storage unavailable")


@app.get("/api/wardrobe")
def get_wardrobe(user_id: str):
    result = _wardrobe_response(user_id)
    if result.get("wardrobe_error"):
        raise HTTPException(status_code=503, detail=result["wardrobe_error"])
    return result


def _change_wardrobe(user_id, operation, item_id=None, item=None):
    try:
        items = wardrobe_store.mutate(user_id, operation, item_id, item)
        return {"status": "success", "wardrobe_items": items}
    except wardrobe_store.StorageUnavailable:
        raise HTTPException(status_code=503, detail="옷장에 저장하지 못했어요. 다시 시도해 주세요.")
    except KeyError:
        raise HTTPException(status_code=404, detail="아이템을 찾지 못했어요. 새로고침해 주세요.")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.post("/api/wardrobe/add")
def add_wardrobe(req: WardrobeItemRequest):
    return _change_wardrobe(req.user_id, "add", item=req.model_dump())


@app.put("/api/wardrobe/edit/{item_id}")
def edit_wardrobe(item_id: int, req: WardrobeItemRequest):
    return _change_wardrobe(req.user_id, "edit", item_id, req.model_dump())


@app.delete("/api/wardrobe/delete/{item_id}")
def delete_wardrobe(item_id: int, user_id: str):
    return _change_wardrobe(user_id, "delete", item_id)

def _is_tester(user_id):
    # Explicit server-side allowlist only; never infer tester status from client data.
    return user_id in {v.strip() for v in os.getenv('DALHA_TEST_USER_IDS', '').split(',') if v.strip()}


def _purchase_result(user_id, user, focus=None):
    """결제 응답. focus 는 지금 열어 줄 풀이(같은 종류를 사주·해마다 여러 건 가질 수 있어 순번을 알려 준다)."""
    result = {'status': 'success', 'new_balance': user['coin'], 'unlocked_reports': client_reports(user_id),
              'annual_sale_year': _annual_sale_year()}
    if focus is not None:
        same = lambda r: all(r.get(k) == focus.get(k) for k in ('report_key', 'saju_key', 'report_year'))
        index = next((i for i, r in enumerate(reports_db.get(user_id, [])) if same(r)), None)
        if index is not None:
            result['focus_index'] = index
    return result


def _partner_from_request(req):
    """상대 정보 검사(궁합·상견례 공용). 통과하면 사주 계산에 넣을 사전."""
    if not all((req.partner_name, req.partner_gender, req.partner_birth_year, req.partner_birth_month, req.partner_birth_day)):
        raise HTTPException(status_code=400, detail="상대방 사주 정보를 모두 입력해 주세요.")
    if req.partner_gender not in {"male", "female"}:
        raise HTTPException(status_code=400, detail="상대방 성별을 확인해 주세요.")
    if req.partner_calendar_type not in {"solar", "lunar", "leap"}:
        raise HTTPException(status_code=400, detail="상대방 양력·음력을 확인해 주세요.")
    clock = _partner_clock_fields(req)
    if clock is None:
        raise HTTPException(status_code=400, detail="상대방이 태어난 시각을 확인해 주세요.")
    try:
        date(req.partner_birth_year, req.partner_birth_month, req.partner_birth_day)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="상대방 생년월일을 확인해 주세요.") from exc
    return dict(name=req.partner_name, gender=req.partner_gender, birth_year=req.partner_birth_year,
                birth_month=req.partner_birth_month, birth_day=req.partner_birth_day,
                calendar_type=req.partner_calendar_type, **clock)


def _pick_person(user, name):
    core = calculate_myeongri_core(_birth_input_from_user(user, name), target_date=_kst_today())
    return date_pick.Person(core, f'{name}님', user['gender'], user['birth_year'])


def _date_pick_args(req, user):
    """고른 것 검사 → date_pick_report.build 에 넣을 값. 지난 날은 고르지 않게 내일부터 본다."""
    topic, option, days = req.pick_topic, req.pick_option or '', req.pick_days or 'any'
    if topic not in date_pick.TOPICS or days not in date_pick.DAYS:
        raise HTTPException(status_code=422, detail='무슨 일인지 먼저 골라 주세요.')
    if date_pick_copy.OPTIONS[topic] and option not in date_pick_copy.OPTIONS[topic]:
        raise HTTPException(status_code=422, detail='어떤 경우인지 골라 주세요.')
    if req.pick_months not in date_pick.MONTHS.get(topic, date_pick.DEFAULT_MONTHS):
        raise HTTPException(status_code=422, detail='기간을 다시 골라 주세요.')
    if topic in date_pick.OFFICE_TOPICS and days == 'weekend':
        raise HTTPException(status_code=422, detail='요일을 다시 골라 주세요.')
    today = _kst_today()
    try:
        first = date(*map(int, (req.pick_start or today.strftime('%Y-%m')).split('-')), 1)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail='시작하는 달을 다시 골라 주세요.') from exc
    ahead = (first.year - today.year) * 12 + first.month - today.month
    if not 0 <= ahead <= 11:
        raise HTTPException(status_code=422, detail='시작하는 달은 지금부터 열두 달 안에서 골라 주세요.')
    partner = _partner_from_request(req) if topic == 'meet' else None
    return dict(topic=topic, option=option, start=max(first, today + datetime.timedelta(days=1)), months=req.pick_months,
                weekdays=days, partner=partner, first=first.strftime('%Y-%m'))


def _build_date_pick(user, args, others=()):
    partner = args['partner']
    return date_pick_report.build(
        _pick_person(user, _html.escape(user.get('name') or '회원')), args['topic'], args['option'], args['start'], args['months'],
        args['weekdays'], _pick_person(partner, _html.escape(partner['name'])) if partner else None, others)


def _date_pick_key(user, args):
    """같은 사주로 같은 조건을 다시 누르면 새로 사지 않고 그 풀이를 연다."""
    raw = json.dumps([_saju_key(user), args['topic'], args['option'], args['first'], args['months'], args['weekdays'],
                      args['partner']], ensure_ascii=False, sort_keys=True)
    return 'pick:' + hashlib.sha256(raw.encode('utf-8')).hexdigest()[:24]


@app.post('/api/reports/date-pick/check')
def check_date_pick(req: UnlockReportRequest):
    """사기 전에: 그 기간에 좋은 날이 며칠인지만 알려 준다(날짜는 보내지 않는다)."""
    if req.user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    user = hydrate_account(req.user_id)
    if not user.get('profile_complete'):
        raise HTTPException(status_code=422, detail='사주 정보를 먼저 확인해 주세요.')
    args = _date_pick_args(req, user)
    partner = args['partner']
    good, picks = date_pick.find(_pick_person(user, '나'), args['topic'], args['start'], args['months'], args['weekdays'],
                                 _pick_person(partner, '상대') if partner else None)
    return dict(count=len(good), picks=len(picks),
                owned=_pick_index(req.user_id, _date_pick_key(user, args)))


def _pick_index(user_id, key):
    return next((i for i, r in enumerate(reports_db.get(user_id, [])) if r.get('partner_key') == key), None)


def _unlock_date_pick(req, user):
    args = _date_pick_args(req, user)
    key = _date_pick_key(user, args)
    if _pick_index(req.user_id, key) is not None:
        return dict(_purchase_result(req.user_id, user), focus_index=_pick_index(req.user_id, key))
    cost = report_access.REPORT_PRICES['datepick']
    others = [(r['pick_label'], r['pick_best']) for r in reports_db.get(req.user_id, [])
              if r.get('report_key') == 'datepick' and r.get('pick_best') and r.get('pick_topic') != args['topic']
              and r.get('saju_key') == _saju_key(user)]
    built = _build_date_pick(user, args, others)
    if built is None:      # 좋은 날이 없으면 팔지 않는다
        raise HTTPException(status_code=422, detail='이 기간에는 권할 만한 날이 없어요. 기간을 넓히거나 요일을 바꿔 보세요.')
    if user['coin'] < cost:
        raise HTTPException(status_code=400, detail='Insufficient coins')
    report = dict(report_key='datepick', report_title=built['title'], report_content=built['content'],
                  created_at=_kst_today().strftime('%Y.%m.%d'), narrative_version=built['version'],
                  reading_context=dict(sub_option=date_pick_copy.OPTIONS[args['topic']].get(args['option'], ''), relation=''),
                  pick_topic=args['topic'], pick_label=built['label'], pick_best=built['best'],
                  partner_key=key, saju_key=_saju_key(user), basis=_report_basis(user))
    if args['partner']:
        report['partner_basis'] = args['partner']
    try:
        assets = wallet_store.buy_report(req.user_id, 'datepick', cost, report)
    except ValueError:
        raise HTTPException(status_code=400, detail='Insufficient coins')
    except wallet_store.StorageUnavailable:
        raise HTTPException(status_code=503, detail='풀이를 열지 못했어요. 다시 시도해 주세요.')
    user['coin'] = assets['balance']
    reports_db[req.user_id] = assets['reports']
    return dict(_purchase_result(req.user_id, user), focus_index=_pick_index(req.user_id, key))


@app.post("/api/reports/unlock")
def unlock_report(req: UnlockReportRequest):
    if req.user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    
    prices = report_access.REPORT_PRICES
    if req.report_key not in prices:
        raise HTTPException(status_code=422, detail='볼 수 없는 풀이예요.')
    cost = prices[req.report_key]
    user = hydrate_account(req.user_id)
    if req.report_key == 'datepick':
        if not user.get('profile_complete'):
            raise HTTPException(status_code=422, detail='사주 정보를 먼저 확인해 주세요.')
        return _unlock_date_pick(req, user)
    if req.report_key != "gunghap":
        if not user.get('profile_complete'):
            raise HTTPException(status_code=422, detail='사주 정보를 먼저 확인해 주세요.')
        # 같은 사주로 이미 샀으면 다시 결제하지 않는다. 내 정보를 다른 사주로 바꿨다면 새 구매다.
        owned = _owned_for_current_saju(req.user_id, req.report_key, user)
        if owned:
            return _purchase_result(req.user_id, user, owned)
    if not report_access.on_sale(req.report_key, _is_tester(req.user_id)):
        raise HTTPException(status_code=403, detail='이 풀이는 곧 열려요. 조금만 기다려 주세요.')
    partner_key = None
    if req.report_key == "gunghap":
        required = (
            req.partner_name, req.partner_gender, req.partner_birth_year,
            req.partner_birth_month, req.partner_birth_day,
        )
        if not all(required):
            raise HTTPException(status_code=400, detail="상대방 사주 정보를 모두 입력해 주세요.")
        if req.partner_gender not in {"male", "female"}:
            raise HTTPException(status_code=400, detail="상대방 성별을 확인해 주세요.")
        if req.partner_calendar_type not in {"solar", "lunar", "leap"}:
            raise HTTPException(status_code=400, detail="상대방 양력·음력을 확인해 주세요.")
        partner_clock = _partner_clock_fields(req)
        if partner_clock is None:
            raise HTTPException(status_code=400, detail="상대방이 태어난 시각을 확인해 주세요.")
        try:
            date(req.partner_birth_year, req.partner_birth_month, req.partner_birth_day)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="상대방 생년월일을 확인해 주세요.") from exc
        # 궁합은 상대마다 따로 산다. 같은 상대·같은 관계를 다시 보내면 새로 결제하지 않고 그 풀이를 돌려준다.
        partner_key = _partner_identity(req, partner_clock)
        for r in reports_db[req.user_id]:
            if r.get('report_key') == 'gunghap' and r.get('partner_key') == partner_key:
                return {'status':'success', 'new_balance':user['coin'], 'unlocked_reports':client_reports(req.user_id),
                        'focus_index':_gunghap_focus_index(req.user_id, partner_key)}
    if user["coin"] < cost:
        raise HTTPException(status_code=400, detail="Insufficient coins")

    rep_data = generate_detailed_report(
        req.report_key,
        req.sub_option,
        req.partner_name,
        req.relation,
        user.get("name", "회원"),
        user=user,
        is_unlocked=True,   # 위에서 복채 잔액을 확인했다. 이 본문은 buy_report 가 성공해야만 응답에 실린다.
        partner={
            "name": req.partner_name,
            "gender": req.partner_gender,
            "birth_year": req.partner_birth_year,
            "birth_month": req.partner_birth_month,
            "birth_day": req.partner_birth_day,
            "calendar_type": req.partner_calendar_type,
            **partner_clock,
        } if req.report_key == "gunghap" else None,
        report_year=_annual_sale_year() if req.report_key == "sinnian" else None,
    )
    new_report = {
        "report_key": req.report_key,
        "report_title": rep_data["title"],
        "report_content": rep_data["content"],
        "created_at": _kst_today().strftime("%Y.%m.%d")
    }
    new_report.update(narrative_version=rep_data.get('narrative_version'),
                      reading_context=dict(sub_option=req.sub_option, relation=req.relation))
    if partner_key:
        new_report['partner_key'] = partner_key
        # 12/25 정오님: 궁합 화면 위에 두 사람(풀이 대상)을 보이려고 산 때의 내 사주와 상대 정보를 저장한다.
        # 궁합은 사주에 묶이지 않으므로 saju_key 는 두지 않는다(다시 쓰기·잠금 판단에 쓰이지 않음).
        new_report['basis'] = _report_basis(user)
        new_report['partner_basis'] = dict(name=req.partner_name, gender=req.partner_gender,
                                           birth_year=req.partner_birth_year, birth_month=req.partner_birth_month,
                                           birth_day=req.partner_birth_day, calendar_type=req.partner_calendar_type,
                                           **partner_clock)
    else:
        new_report.update(saju_key=_saju_key(user), basis=_report_basis(user))
    if req.report_key == 'sinnian':
        new_report['report_year'] = rep_data.get('report_year') or _annual_sale_year()

    try:
        assets = wallet_store.buy_report(req.user_id, req.report_key, cost, new_report)
    except ValueError:
        raise HTTPException(status_code=400, detail='Insufficient coins')
    except wallet_store.StorageUnavailable:
        raise HTTPException(status_code=503, detail='풀이를 열지 못했어요. 다시 시도해 주세요.')
    user['coin'] = assets['balance']
    reports_db[req.user_id] = assets['reports']

    if partner_key:
        return dict(_purchase_result(req.user_id, user), focus_index=_gunghap_focus_index(req.user_id, partner_key))
    return _purchase_result(req.user_id, user, new_report)


class DeleteReportRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=100)
    report_key: str = Field(min_length=1, max_length=40)
    index: int = Field(ge=0, le=100000)
    expected_title: str = Field(min_length=1, max_length=300)


@app.post("/api/reports/delete")
def delete_report(req: DeleteReportRequest):
    """궁합과 날짜 고르기만 지울 수 있다(여러 건 사는 풀이). 나머지 풀이는 지우지 않는다."""
    if req.user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    if req.report_key not in ("gunghap", "datepick"):
        raise HTTPException(status_code=422, detail="삭제할 수 없는 풀이예요.")
    hydrate_account(req.user_id)
    try:
        assets = wallet_store.delete_report(req.user_id, req.report_key, req.index, req.expected_title)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail="이미 지워졌거나 목록이 바뀌었어요. 다시 열어 주세요.") from exc
    except wallet_store.StorageUnavailable as exc:
        raise HTTPException(status_code=503, detail="잠시 후 다시 시도해 주세요.") from exc
    users_db[req.user_id]['coin'] = assets['balance']
    reports_db[req.user_id] = assets['reports']
    return {"status": "success", "new_balance": assets['balance'], "unlocked_reports": client_reports(req.user_id)}


def _gunghap_focus_index(user_id, partner_key):
    """화면이 바로 열어 줄 궁합 풀이의 자리(보관함 배열 순서). 못 찾으면 None."""
    for i in range(len(reports_db[user_id]) - 1, -1, -1):
        r = reports_db[user_id][i]
        if r.get('report_key') == 'gunghap' and r.get('partner_key') == partner_key:
            return i
    return None


class PreviewReportRequest(BaseModel):
    user_id: str
    report_key: str
    sub_option: Optional[str] = "기본"


class AnnualFreeRequest(BaseModel):
    user_id: str


@app.post('/api/reports/annual-free')
def annual_free_year(req: AnnualFreeRequest):
    """12/10 정오님: 12월에는 다음 해 올해운세만 팔고, 끝나 가는 올해 풀이(총운·월별 전부)는 무료로 보여 준다.

    12월이 아니면 쓰지 않는다(422). 보관함에 저장하지 않고 그때그때 만든다.
    """
    if req.user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    user = hydrate_account(req.user_id)
    today = _kst_today()
    if today.month != 12:
        raise HTTPException(status_code=422, detail='올해 풀이 무료 보기는 12월에만 열려요.')
    if not user.get('profile_complete'):
        raise HTTPException(status_code=422, detail='사주 정보를 먼저 확인해 주세요.')
    generated = generate_detailed_report('sinnian', '기본', '', '', user.get('name', '회원'), user=user,
                                         report_year=today.year, is_unlocked=True)
    return dict(status='free', report_key='sinnian', report_year=today.year, report_title=generated['title'],
                report_content=generated['content'], created_at=today.strftime('%Y.%m.%d'))


# 12/11 정오님: 미리보기 옆 '견본 보기' — 가상 인물의 전체 풀이. 테마마다 내용이 가장 풍부하게 나오는 사주를 골랐다
# (1978~1998년생 무작위 600명 중 풀이 글자 수가 가장 많은 사람, /tmp 스크립트 pick_samples). 이름은 가상.
SAMPLE_PROFILES = {
    'business': dict(name='도윤', gender='male', birth_year=1980, birth_month=1, birth_day=21, sijin_index=1),
    'venture': dict(name='지훈', gender='male', birth_year=1994, birth_month=8, birth_day=21, sijin_index=11),
    'love': dict(name='서윤', gender='female', birth_year=1983, birth_month=10, birth_day=28, sijin_index=7),
    'health': dict(name='민준', gender='male', birth_year=1988, birth_month=12, birth_day=24, sijin_index=1),
    'wealth': dict(name='수아', gender='female', birth_year=1979, birth_month=3, birth_day=8, sijin_index=5),
    'study': dict(name='하은', gender='female', birth_year=1989, birth_month=8, birth_day=8, sijin_index=11),
    'family': dict(name='수진', gender='female', birth_year=1993, birth_month=8, birth_day=5, sijin_index=8),
    'daewoon': dict(name='지아', gender='female', birth_year=1983, birth_month=12, birth_day=1, sijin_index=8),
    # 2027-01-01 정오님: 올해운세에도 '샘플 보기'. 지금 파는 해(_annual_sale_year) 풀이로 만든다. 이름은 가상.
    'sinnian': dict(name='유나', gender='female', birth_year=1990, birth_month=6, birth_day=14, sijin_index=5),
}
SAMPLE_PROFILES['datepick'] = dict(name='지안', gender='female', birth_year=1987, birth_month=10, birth_day=18, sijin_index=2)
_SAMPLE_CACHE: Dict[tuple, Dict[str, Any]] = {}


class SampleRequest(BaseModel):
    report_key: str


@app.post('/api/reports/sample')
def sample_reading(req: SampleRequest):
    """견본 풀이(가상 인물 전체). 로그인과 상관없고 저장·차감 없음. 하루 단위로 만들어 둔다(12개월 흐름이 날짜를 따라서)."""
    profile = SAMPLE_PROFILES.get(req.report_key)
    if not profile:
        raise HTTPException(status_code=404, detail='샘플이 없는 풀이예요.')
    key = (req.report_key, _kst_today().isoformat())
    if key not in _SAMPLE_CACHE and req.report_key == 'datepick':
        built = _build_date_pick(dict(profile, calendar_type='solar'), dict(
            topic='move', option='rent', start=_kst_today() + datetime.timedelta(days=1), months=3, weekdays='any', partner=None))
        _SAMPLE_CACHE[key] = dict(status='sample', report_key='datepick', report_title=built['title'],
                                  report_content=built['content'], sample_name=profile['name'],
                                  sample_label=f"{profile['birth_year']}년생 {'여성' if profile['gender'] == 'female' else '남성'}")
    if key not in _SAMPLE_CACHE:
        user = dict(profile, calendar_type='solar', profile_complete=True)
        year = _annual_sale_year() if req.report_key == 'sinnian' else None
        generated = generate_detailed_report(req.report_key, '기본', '', '', profile['name'], user=user,
                                             report_year=year, is_unlocked=True)
        if len(_SAMPLE_CACHE) > 40:
            _SAMPLE_CACHE.clear()
        _SAMPLE_CACHE[key] = dict(status='sample', report_key=req.report_key, report_title=generated['title'],
                                  report_content=generated['content'], sample_name=profile['name'],
                                  sample_label=f"{profile['birth_year']}년생 {'여성' if profile['gender'] == 'female' else '남성'}",
                                  **({'report_year': year} if year else {}))
    return _SAMPLE_CACHE[key]


_LIFETIME_FREE_UNTIL = '<section class="lifetime-v3-section" data-lifetime-section="core">'


def _lifetime_preview(content: str) -> str:
    """평생운세 미리보기: 머리(원국표) + 1번 칸까지만 남기고, 2번부터는 번호·제목 목록만 붙인다."""
    cut = content.find(_LIFETIME_FREE_UNTIL)
    if cut < 0:
        return ''   # 모양을 모르면 본문을 흘리지 않는다
    rest = content[cut:]
    titles = re.findall(r'<h[23][^>]*>\s*(\d+)\.\s*([^<]+?)\s*</h[23]>', rest)
    toc = ''.join(f'<li><span class="locked-num">{int(n):02d}</span> {t}</li>' for n, t in titles)
    head = content[:cut].replace('data-lifetime-section="map"', 'data-lifetime-section="map" data-paywall="free"', 1)
    return head + f'<section data-paywall="locked"><ul data-locked-toc>{toc}</ul></section></div>'


@app.post('/api/reports/preview')
def preview_report(req: PreviewReportRequest):
    """구매 전 무료 미리보기(1·2단). 3·4단 본문은 만들지도, 보내지도 않는다.

    이미 산 풀이는 보관함에 저장된 본문을 그대로 돌려준다. is_unlocked 는 이 함수 안에서 항상 False 로 생성하며
    요청 값으로는 바뀌지 않는다.
    """
    if req.report_key not in report_access.PREVIEW_REPORTS:
        raise HTTPException(status_code=422, detail='미리보기가 없는 풀이예요.')
    if req.user_id not in users_db:
        raise HTTPException(status_code=404, detail="User not found")
    user = hydrate_account(req.user_id)
    if req.report_key in report_access.FREE_REPORTS:
        if not user.get('profile_complete'):
            raise HTTPException(status_code=422, detail='사주 정보를 먼저 확인해 주세요.')
        generated = generate_detailed_report(req.report_key, '기본', '', '',
                                             user.get('name', '회원'), user=user, is_unlocked=False)
        return dict(status='free', report_key=req.report_key, is_unlocked=False, price_coins=0,
                    title=generated['title'], content=generated['content'],
                    narrative_version=generated.get('narrative_version'))
    if req.report_key == 'daewoon':
        # 12/10 정오님: 평생운세는 450 복채. 안 산 사람에게는 원국표 + 1번 칸만 보내고, 나머지는 제목만(본문은 보내지 않음).
        if not user.get('profile_complete'):
            raise HTTPException(status_code=422, detail='사주 정보를 먼저 확인해 주세요.')
        stored = _owned_for_current_saju(req.user_id, 'daewoon', user)
        if stored:
            return dict(status='owned', report_key='daewoon', report=_client_report(stored, _saju_key(user)))
        generated = generate_detailed_report('daewoon', '기본', '', '', user.get('name', '회원'), user=user, is_unlocked=False)
        return dict(status='preview', report_key='daewoon', is_unlocked=False,
                    price_coins=report_access.REPORT_PRICES['daewoon'],
                    on_sale=report_access.on_sale('daewoon', _is_tester(req.user_id)),
                    title=generated['title'], content=_lifetime_preview(generated['content']),
                    narrative_version=generated.get('narrative_version'))
    stored = _owned_for_current_saju(req.user_id, req.report_key, user) if user.get('profile_complete') else None
    if stored:
        return dict(status='owned', report_key=req.report_key, report=_client_report(stored, _saju_key(user)))
    if not user.get('profile_complete'):
        raise HTTPException(status_code=422, detail='사주 정보를 먼저 확인해 주세요.')
    generated = generate_detailed_report(req.report_key, req.sub_option or '기본', '', '',
                                         user.get('name', '회원'), user=user, is_unlocked=False)
    return dict(status='preview', report_key=req.report_key, is_unlocked=False,
                price_coins=report_access.REPORT_PRICES[req.report_key],
                on_sale=report_access.on_sale(req.report_key, _is_tester(req.user_id)),
                title=generated['title'], content=generated['content'],
                narrative_version=generated.get('narrative_version'))


# --- 구매한 풀이는 '그 해(그 주제)를 볼 권리'다 -------------------------------
# 사용자에게 '새로 받기' 버튼을 보이지 않는다. 문구·엔진 버전이 바뀌면 보관함을 열 때 서버가
# 조용히 최신 풀이로 바꿔 준다. 이전 원문은 서버 안(previous_versions)에만 남기고 화면에는 보내지 않는다.
# 바꿀 수 없는 경우(궁합처럼 상대 정보가 없음, 상황 선택값이 없음, 연도를 모름, 생성·저장 실패)는
# 기존 풀이를 그대로 두고 다음에 다시 시도한다. 결제일·잔액·다른 풀이는 건드리지 않는다.
logger = logging.getLogger('dalha.reports')
AUTO_UPDATE_KEYS = ('sinnian', 'daewoon', 'wealth', 'business', 'venture', 'love', 'health', 'study', 'family')


def _report_target_version(report_key):
    from app.engine.services.reading_editorial import THEME_VERSION
    from app.engine.services.career import CAREER_NARRATIVE_VERSION
    from app.engine.services.love import LOVE_NARRATIVE_VERSION
    from app.engine.services.health import HEALTH_NARRATIVE_VERSION
    from app.engine.services.wealth import WEALTH_NARRATIVE_VERSION
    from app.engine.services.study import STUDY_NARRATIVE_VERSION
    from app.engine.services.venture import VENTURE_NARRATIVE_VERSION
    from app.engine.services.family import FAMILY_NARRATIVE_VERSION
    from app.engine.services.lifetime import LIFETIME_NARRATIVE_VERSION
    if report_key not in AUTO_UPDATE_KEYS:
        return None
    return {
        'sinnian': ANNUAL_NARRATIVE_VERSION, 'daewoon': LIFETIME_NARRATIVE_VERSION,
        'business': CAREER_NARRATIVE_VERSION, 'love': LOVE_NARRATIVE_VERSION,
        'health': HEALTH_NARRATIVE_VERSION, 'wealth': WEALTH_NARRATIVE_VERSION, 'study': STUDY_NARRATIVE_VERSION,
        'venture': VENTURE_NARRATIVE_VERSION, 'family': FAMILY_NARRATIVE_VERSION,
    }.get(report_key, THEME_VERSION)


def _owned_year(original):
    import re
    year = original.get('report_year')
    if isinstance(year, int) and not isinstance(year, bool) and 1900 <= year <= 9999:
        return year
    matched = (re.search(r'data-report-year=["\x27](\d{4})["\x27]', original.get('report_content', ''))
               or re.match(r'^(\d{4})\b', original.get('report_title', '')))
    year = int(matched.group(1)) if matched else None
    return year if year and 1900 <= year <= 9999 else None


def _rebuilt_report(original, target_version):
    """구매한 풀이를 '산 사주'(basis)로 다시 쓴다. 지금 프로필은 쓰지 않는다. 다시 쓸 근거가 부족하면 None."""
    user = original.get('basis')
    if not user:                    # 누구 사주로 산 것인지 모르면 다른 사람 풀이로 바꿔 버리지 않는다.
        return None
    from app.engine.services.career_copy import STATUS_TRACK as CAREER_OPTIONS
    key = original['report_key']
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat()
    if key == 'sinnian':
        year = _owned_year(original)
        if year is None:            # 산 해를 모르면 올해로 바꿔 버리지 않는다.
            return None
        generated = generate_detailed_report('sinnian', '기본', '', '', user.get('name', '회원'),
                                             user=user, report_year=year)
        return dict(report_title=generated['title'], report_content=generated['content'],
                    narrative_version=target_version, report_year=year,
                    refreshed_at=now, profile_basis='purchase_saju')
    context = original.get('reading_context') or {}
    option = context.get('sub_option', '기본')
    # 애정운은 11/06부터 연애 상태를 고르지 않으므로(love-v3) 저장된 상황 값과 관계없이 다시 쓴다.
    # 직업운: 지금 화면은 상황을 묻지 않고 '기본'으로 산다. 저장된 값이 '기본'이면 그대로 다시 쓰고,
    # 상황 값이 아예 없거나 모르는 값이면 사용자가 고른 상황을 짐작하지 않는다.
    if key == 'business' and not (option in CAREER_OPTIONS or context.get('sub_option') == '기본'):
        return None
    generated = generate_detailed_report(key, option, '', context.get('relation', ''), user.get('name', '회원'),
                                         user=user, is_unlocked=True)
    return dict(report_title=generated['title'], report_content=generated['content'],
                narrative_version=generated.get('narrative_version', target_version),
                profile_basis='purchase_saju', reading_context=dict(context, sub_option=option),
                refreshed_at=now)


def _bind_old_reports(user_id, user):
    """이 규칙 전에 산 풀이(basis 없음)를 지금 저장된 사주에 한 번 묶는다.

    그때는 프로필과 풀이가 늘 같은 사람이었다. 다만 제목의 이름이 지금 이름과 다르면(이미 프로필을 바꿔 둔 계정)
    누구 사주인지 알 수 없으므로 묶지 않는다 — 그 풀이는 그대로 두고 다시 쓰지도 않는다.
    """
    import re
    stamps = []
    for report in reports_db.get(user_id, []):
        if report.get('report_key') not in SAJU_BOUND_KEYS or report.get('saju_key'):
            continue
        named = re.search(r'(\S+?)님', report.get('report_title') or '')
        if named and named.group(1) != (user.get('name') or ''):
            continue
        stamps.append((report, dict(saju_key=_saju_key(user), basis=_report_basis(user))))
    if not stamps:
        return
    try:
        reports_db[user_id] = wallet_store.stamp_reports(user_id, stamps)['reports']
    except (ValueError, wallet_store.StorageUnavailable):
        logger.warning('옛 풀이를 사주에 묶지 못함 user=%s', user_id)


def bring_reports_up_to_date(user_id):
    """보관함의 풀이 중 버전이 낡은 것을 '산 사주'의 최신 풀이로 바꾼다. 실패한 것은 그대로 둔다."""
    user = users_db.get(user_id) or hydrate_account(user_id)
    if not user.get('profile_complete'):
        return reports_db.get(user_id, [])
    _bind_old_reports(user_id, user)
    for original in list(reports_db.get(user_id, [])):
        target = _report_target_version(original.get('report_key'))
        if target is None or original.get('narrative_version') == target:
            continue
        try:
            replacement = _rebuilt_report(original, target)
        except Exception:
            logger.warning('구매한 풀이 자동 갱신 실패(생성) user=%s key=%s', user_id, original.get('report_key'),
                           exc_info=True)
            continue
        if replacement is None:
            continue
        try:
            assets = wallet_store.refresh_owned_report(user_id, original['report_key'], original, replacement)
        except (ValueError, wallet_store.StorageUnavailable):
            logger.warning('구매한 풀이 자동 갱신 실패(저장) user=%s key=%s', user_id, original.get('report_key'))
            continue
        user['coin'] = assets['balance']
        reports_db[user_id] = assets['reports']
    return reports_db.get(user_id, [])


SERVER_ONLY_REPORT_FIELDS = ('previous_versions', 'partner_key', 'saju_key', 'basis', 'partner_basis')


def _client_report(report, current_saju):
    """화면용 풀이 한 건. 사주에 묶이는 풀이는 지금 사주의 것인지(for_current_saju)와 누구 풀이인지(basis_label)를 붙인다."""
    shown = {k: v for k, v in report.items() if k not in SERVER_ONLY_REPORT_FIELDS}
    bound = report.get('report_key') in SAJU_BOUND_KEYS
    shown['for_current_saju'] = (not bound) or report.get('saju_key') == current_saju
    if report.get('report_key') == 'sinnian':
        # 해마다 따로 사는 풀이: 지금 파는 해(sale) / 12월에 아직 읽는 올해 것(current) / 지난 해(past, 보관함에서만).
        year, today = _owned_year(report), _kst_today()
        shown['report_year'] = year
        shown['annual_role'] = ('sale' if year == _annual_sale_year(today) else
                                'current' if year == today.year else 'past')
    if bound and report.get('basis'):
        shown['basis_label'] = _basis_label(report['basis'])
        shown['basis_detail'] = _basis_detail(report['basis'])
    if report.get('report_key') == 'datepick' and report.get('basis'):
        shown['basis_detail'] = _basis_detail(report['basis'])
    if report.get('report_key') in ('gunghap', 'datepick') and report.get('partner_basis'):
        # 12/25: 궁합 풀이 대상 두 사람. 이 규칙 전에 산 궁합은 상대 정보가 없어 보이지 않는다.
        if report.get('basis'):
            shown['basis_detail'] = _basis_detail(report['basis'])
        shown['partner_detail'] = _basis_detail(dict(report['partner_basis'], name=report['partner_basis'].get('name') or '상대'))
    return shown


def client_reports(user_id):
    """화면에 보내는 보관함. 이전 원문과 사주 원본은 서버에만 둔다."""
    reports = bring_reports_up_to_date(user_id)
    user = users_db.get(user_id) or {}
    current = _saju_key(user) if user.get('profile_complete') else None
    return [_client_report(r, current) for r in reports]

# Date-specific Korean daily zodiac/star guides.
from zodiac_daily import build_daily_zodiac


@app.get("/api/zodiac-fortune")
def get_zodiac_fortune(type: str, key: str, response: Response):
    response.headers["Cache-Control"] = "no-store"
    try:
        return build_daily_zodiac(type, key)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


from tarot_catalog import DECK as TAROT_DECK


class TarotDrawRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=100)
    slot: int = Field(ge=1, le=3)
    request_id: str = Field(min_length=16, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    is_paid: bool = False
    expected_day: Optional[str] = Field(default=None, pattern=r'^\d{4}-\d{2}-\d{2}$')


@app.post("/api/daily-tarot/draw")
def draw_daily_tarot(req: TarotDrawRequest):
    try:
        return tarot_service.draw(users_db, TAROT_DECK, random.choice, **req.model_dump())
    except tarot_service.DrawError as exc:
        raise HTTPException(status_code=exc.status, detail=exc.detail)
    except wardrobe_store.StorageUnavailable:
        raise HTTPException(status_code=503, detail={'code':'storage_unavailable','message':'카드를 저장하지 못했어요. 다시 시도해 주세요.'})


@app.get('/api/daily-tarot/state')
def daily_tarot_state(user_id: str):
    if user_id not in users_db:
        raise HTTPException(status_code=401, detail='로그인 상태를 확인해 주세요.')
    return tarot_service.get_state(user_id)



@app.get("/api/daily-tarot")
def get_daily_tarot(slot: int, user_id: Optional[str] = None, is_paid: Optional[bool] = False):
    # Legacy previews stay read-only: coin spending requires an explicit POST.
    if is_paid:
        raise HTTPException(status_code=405, detail="페이지를 새로고침한 뒤 카드를 선택해 주세요.")
    card = random.choice(TAROT_DECK)
    return {**card, "description": tarot_service.DESCRIPTIONS.get(card["name"], "")}

@app.post("/api/user/charge-coin")
def charge_coin(req: ChargeCoinRequest):
    if not _is_tester(req.user_id):
        raise HTTPException(status_code=403, detail='테스트 계정만 가상 충전할 수 있어요.')
    try:
        with wallet_store.locked(req.user_id) as (_, _, assets):
            if assets['balance'] + req.amount > 1000000:
                raise ValueError('test_balance_limit')
            assets['balance'] += req.amount
    except ValueError:
        raise HTTPException(status_code=400, detail='테스트 복채 한도를 넘었어요.')
    users_db[req.user_id]['coin'] = assets['balance']
    return {'status':'success', 'new_balance':assets['balance'], 'test_only':True}

if os.path.exists("index.html"):
    @app.get("/")
    def serve_index():
        return FileResponse("index.html")

    # 12/14: 네이버·구글 검색 수집용. 첫 화면 한 장만 알리고 API·시안 화면은 막는다.
    @app.get("/robots.txt", include_in_schema=False)
    def serve_robots():
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse("User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /design/\n\nSitemap: https://dalha.kr/sitemap.xml\n")

    # 12/14: 네이버 서치어드바이저 소유 확인(https://dalha.kr). 지우면 소유 확인이 풀린다.
    @app.get("/naver6c32229ba7d5361b1b4972e550c064b1.html", include_in_schema=False)
    def serve_naver_site_verification():
        from fastapi.responses import HTMLResponse
        return HTMLResponse("naver-site-verification: naver6c32229ba7d5361b1b4972e550c064b1.html")

    @app.get("/sitemap.xml", include_in_schema=False)
    def serve_sitemap():
        from fastapi.responses import Response
        xml = ('<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
               '  <url><loc>https://dalha.kr/</loc><changefreq>daily</changefreq><priority>1.0</priority></url>\n'
               '</urlset>\n')
        return Response(xml, media_type="application/xml")

    @app.get("/design/{variant}", include_in_schema=False)
    def serve_design_comparison(variant: str):
        if variant == "fashion-age-research":
            return FileResponse("assets/fashion-age-research.html", headers={"X-Robots-Tag": "noindex, nofollow"})
        if variant == "compare":
            return FileResponse("assets/design-compare.html", headers={"X-Robots-Tag": "noindex, nofollow"})
        if variant not in {"clear", "moonlight"}:
            raise HTTPException(status_code=404, detail="Unknown design")
        return FileResponse("index.html", headers={"X-Robots-Tag": "noindex, nofollow"})
