"""오늘의 부적 명세 (2026-11-17 정오님 결정).

부적은 그날의 뜻을 글로 풀지 않는다. 서버는 "어떤 부적을 그릴지"만 정하고(이 모듈), 화면(assets/talisman.js)이
같은 명세로 같은 그림을 그린다. 같은 날 같은 계정이면 같은 그림이다.

고르는 순서(하루에 하나):
  1. 튀는 분야가 있으면 분야(금전·사람·일) × 방향(좋음·주의) — 오늘의 운세가 제목 옆에 붙이는 분야와 같다.
     건강은 분야 판정 순서(사람 → 건강 → 금전 → 일)와 문턱 때문에 튀는 분야가 된 적이 없어(150명 × 45일 0건) 부적을 두지 않는다.
     혹시 나오면 신살 쪽으로 간다.
  2. 없으면 그날 일지 기준 12신살 × 그날 등급(좋음·보통·주의).
오행 한자(작은 글자)는 항상 행운 색 1칸과 같은 오행(luck_element)이다.

가운데 합자 부품 이름은 assets/talisman.js 의 PARTS 와 같아야 한다(tests/test_daily_talisman.py 가 맞춰 본다).
부품 이름은 화면 그림의 이름일 뿐 한자 뜻을 맞춘 것이 아니다. 그날의 뜻은 카드가 말하고 부적은 말하지 않는다.
"""
from __future__ import annotations

import hashlib
from datetime import date

from app.engine.services import daily_shinsal

# 2: 2027-01-01 정오님 확정 — 부적 이름을 한자 이름(한글 읽기)으로 바꾸고 명세에 hanja 를 더했다(docs/design/2027-ui/talisman-names.md).
# 3: 2027-01-02 정오님 — 글을 '오늘의 기운 → 부적의 효용'으로 다시 쓰고, 홈에 쓰는 한 줄(short)을 더했다.
SPEC_VERSION = 3

GOOD_GRADES = frozenset({"좋음", "아주 좋음"})
BAD_GRADES = frozenset({"주의", "나쁨"})

_ELEMENT = {"木": "wood", "火": "fire", "土": "earth", "金": "metal", "水": "water"}

# 분야 → 화면 분야 이름. 건강은 일부러 뺐다(위 설명).
_DOMAIN = {"금전": "money", "사람": "people", "애정·관계": "people", "일": "work"}

# (분야, 방향) → 가운데 합자 부품 3개(위에서 아래로)
DOMAIN_PARTS: dict[tuple[str, str], tuple[str, str, str]] = {
    ("money", "good"): ("yu", "bei", "tian"),
    ("money", "caution"): ("tian", "kou", "bei"),
    ("people", "good"): ("ren2", "yue", "ja"),
    ("people", "caution"): ("ren", "kou", "tian"),
    ("work", "good"): ("gok", "ladder", "ri"),
    ("work", "caution"): ("ladder", "kou", "to"),
}

# 12신살(일지 기준) → 가운데 합자 부품 3개. 방향(좋음·보통·주의)이 달라도 합자는 같고 모양(틀)이 달라진다.
SHINSAL_PARTS: dict[str, tuple[str, str, str]] = {
    "지살": ("to", "mu", "ri"),
    "년살": ("ri", "ren2", "hwa"),
    "월살": ("yue", "kou", "to"),
    "망신": ("ri", "yu", "an"),
    "장성": ("gok", "ren", "ja"),
    "반안": ("an", "tian", "kou"),
    "역마": ("wave", "ren", "cross"),
    "육해": ("dots", "ladder", "chuan"),
    "화개": ("kou", "spiral", "yue"),
    "겁살": ("cross", "su", "hwa"),
    "재살": ("bei", "kou", "ladder"),
    "천살": ("yu", "ren", "an"),
}

# 신살이 부적 위성 글자를 고를 때 쓰는 분야(그림 질감용)
_SHINSAL_DOMAIN = {"지살": "work", "월살": "work", "장성": "work", "천살": "work",
                   "년살": "people", "재살": "people", "겁살": "money"}


# 부적 이름과 글(2027-01-02 정오님). 순서는 오늘 들어온 기운 → 좋은 점과 탈 나기 쉬운 점 → 이 부적의 효용.
# - 읽는 사람 쪽에서 쓴다. 우리가 부적을 쓴 마음("뜻을 담았어요")이나 할 일 권유("~해 보세요")는 넣지 않는다. 조언은 홈의 다른 칸이 맡는다.
# - 효용은 "~하도록 돕는 부적이에요"까지만. 결과를 장담하지 않는다.
# - 살 이름을 밝히고 바로 뜻을 푼다. 돈·사람·일로 고른 부적은 살이 아니므로 살 이름을 쓰지 않는다.
# - 좋은 점과 조심할 점이 한 글에 다 있어 등급(좋음·보통·주의)에 따라 나누지 않는다.
# (이름, 홈에 보이는 한 줄, 크게 보기 전체 글)
DOMAIN_TEXT: dict[tuple[str, str], tuple[str, str, str]] = {
    ("money", "good"): ("재고부", "돈의 기운이 흐르는 날, 들어온 것이 곳간에 머물도록 돕는 부적이에요.",
        "오늘은 돈의 기운이 가볍게 흐르는 날이에요. 들어오는 길이 열리는 만큼 나가는 길도 함께 열려, 모이기 전에 흩어질 수 있어요. 재고부는 흐르는 기운을 곳간에 담듯 모아, 새는 돈은 줄고 들어온 것은 오래 머물도록 돕는 부적이에요."),
    ("money", "caution"): ("수재부", "돈의 기운이 흔들리는 날, 가진 것이 든든히 지켜지도록 돕는 부적이에요.",
        "오늘은 돈의 기운이 흔들리는 날이에요. 작은 지출이 모여 커지고, 들뜬 마음에 계획에 없던 돈이 나갈 수 있어요. 수재부는 흩어지는 기운을 안으로 거두어, 충동은 가라앉고 가진 것은 든든히 지켜지도록 돕는 부적이에요."),
    ("people", "good"): ("화합부", "사람 사이가 부드러운 날, 반가운 마음이 오래 머물도록 돕는 부적이에요.",
        "오늘은 사람 사이의 기운이 부드러워지는 날이에요. 마음이 쉽게 통하지만, 편한 마음에 건넨 말이 가볍게 들릴 수도 있어요. 화합부는 오가는 기운을 둥글게 이어, 서먹함은 풀리고 반가운 마음은 오래 머물도록 돕는 부적이에요."),
    ("people", "caution"): ("신언부", "사람 사이가 날카로워지는 날, 할 말이 부드럽게 전해지도록 돕는 부적이에요.",
        "오늘은 사람 사이의 기운이 날카로워지는 날이에요. 같은 말도 평소보다 세게 들려 서운함이 남기 쉬워요. 신언부는 날 선 기운을 눌러, 할 말은 부드럽게 전해지고 지나친 말은 안에 머물도록 돕는 부적이에요."),
    ("work", "good"): ("선수부", "일이 손에 붙는 날, 먼저 쥔 일이 힘 있게 나아가도록 돕는 부적이에요.",
        "오늘은 일의 기운이 손에 붙는 날이에요. 시작한 일에 속도가 나지만, 이것저것 손대다 보면 힘이 나뉠 수 있어요. 선수부는 뻗는 기운을 한곳으로 모아, 망설임은 줄고 먼저 쥔 일은 힘 있게 나아가도록 돕는 부적이에요."),
    ("work", "caution"): ("완결부", "일이 더디게 도는 날, 하던 일이 단단히 맺어지도록 돕는 부적이에요.",
        "오늘은 일의 기운이 더디게 도는 날이에요. 새로 벌인 일은 자리를 잡는 데 시간이 걸리지만, 하던 일을 여미는 힘은 남아 있어요. 완결부는 흐트러진 기운을 거두어들여, 어수선함은 가라앉고 하던 일은 단단히 맺어지도록 돕는 부적이에요."),
}
SHINSAL_TEXT: dict[str, tuple[str, str, str]] = {
    "지살": ("개로부", "지살이 들어오는 날, 첫걸음이 가볍게 이어지도록 돕는 부적이에요.",
        "오늘은 지살이 들어오는 날이에요. 새로운 자리로 발을 내딛는 기운이라 시작에 힘이 붙지만, 마음이 앞서 발밑을 놓칠 수 있어요. 개로부는 들뜬 기운을 고르게 다스려, 막힌 길은 트이고 첫걸음은 가볍게 이어지도록 돕는 부적이에요."),
    "년살": ("화광부", "도화살이 들어오는 날, 내 매력이 은은하게 드러나도록 돕는 부적이에요.",
        "오늘은 도화살이 들어오는 날이에요. 사람들 눈에 잘 띄어 호감을 얻기 쉽지만, 그만큼 뒷말도 따르기 쉬워요. 화광부는 튀는 기운을 고르게 다스려, 괜한 말은 가라앉고 내 매력은 은은하게 드러나도록 돕는 부적이에요."),
    "월살": ("절용부", "월살이 들어오는 날, 아껴 둔 힘이 제때 쓰이도록 돕는 부적이에요.",
        "오늘은 월살이 들어오는 날이에요. 메마른 땅에 비유하는 기운이라 애쓴 것이 바로 드러나지 않지만, 속으로는 차곡차곡 힘이 모이는 때예요. 절용부는 새어 나가는 기운을 붙들어, 헛수고는 줄고 아껴 둔 힘은 제때 쓰이도록 돕는 부적이에요."),
    "망신": ("진면부", "망신살이 들어오는 날, 참모습이 바르게 전해지도록 돕는 부적이에요.",
        "오늘은 망신살이 들어오는 날이에요. 이름은 무섭게 들려도, 속에 있던 것이 겉으로 드러나는 기운을 말해요. 진심이 잘 전해지는 만큼 감추고 싶던 것도 함께 보일 수 있어요. 진면부는 드러나는 기운을 단정하게 다스려, 흠은 작아지고 참모습은 바르게 전해지도록 돕는 부적이에요."),
    "장성": ("선봉부", "장성살이 들어오는 날, 이끄는 힘이 든든하게 서도록 돕는 부적이에요.",
        "오늘은 장성살이 들어오는 날이에요. 앞에 나서는 장수의 기운이라 주도하는 힘이 강해지지만, 지나치면 고집으로 비칠 수 있어요. 선봉부는 센 기운을 고르게 다스려, 고집은 누그러지고 이끄는 힘은 든든하게 서도록 돕는 부적이에요."),
    "반안": ("안좌부", "반안살이 들어오는 날, 지금의 자리가 단단해지도록 돕는 부적이에요.",
        "오늘은 반안살이 들어오는 날이에요. 말안장에 올라앉은 듯 자리가 편안해지는 기운이지만, 편한 만큼 마음이 느슨해지기도 해요. 안좌부는 느슨한 기운을 다잡아, 흔들림은 가라앉고 지금의 자리는 단단해지도록 돕는 부적이에요."),
    "역마": ("순행부", "역마살이 들어오는 날, 가는 길이 순조롭게 이어지도록 돕는 부적이에요.",
        "오늘은 역마살이 들어오는 날이에요. 움직일수록 일이 풀리는 기운이지만, 오가는 일이 많아 마음까지 어수선해질 수 있어요. 순행부는 바쁜 기운을 차분히 이끌어, 헛걸음은 줄고 가는 길은 순조롭게 이어지도록 돕는 부적이에요."),
    "육해": ("세공부", "육해살이 들어오는 날, 공들인 손길이 남도록 돕는 부적이에요.",
        "오늘은 육해살이 들어오는 날이에요. 잔일이 겹치고 작은 것이 마음에 걸리는 기운이지만, 그만큼 꼼꼼함이 빛나는 때이기도 해요. 세공부는 얽힌 기운을 하나씩 풀어, 번거로움은 덜고 공들인 손길은 남도록 돕는 부적이에요."),
    "화개": ("정돈부", "화개살이 들어오는 날, 생각이 맑게 정리되도록 돕는 부적이에요.",
        "오늘은 화개살이 들어오는 날이에요. 화려함을 덮고 안으로 모이는 기운이라 생각은 깊어지지만, 혼자만의 시간이 길어지면 쓸쓸함도 따라와요. 정돈부는 가라앉는 기운을 가지런히 모아, 쓸쓸함은 옅어지고 생각은 맑게 정리되도록 돕는 부적이에요."),
    "겁살": ("결단부", "겁살이 들어오는 날, 판단이 또렷해지도록 돕는 부적이에요.",
        "오늘은 겁살이 들어오는 날이에요. 이름은 무섭게 들려도, 오래 끌던 것을 끊어 내는 기운을 말해요. 마음먹은 일에 힘이 붙지만 서두르면 놓치는 것이 생길 수 있어요. 결단부는 급한 기운을 눌러, 미련은 옅어지고 판단은 또렷해지도록 돕는 부적이에요."),
    "재살": ("정밀부", "재살이 들어오는 날, 꼼꼼한 눈이 더 밝아지도록 돕는 부적이에요.",
        "오늘은 재살이 들어오는 날이에요. 다툼과 실수를 경계하는 기운이라 신경은 곤두서지만, 덕분에 빈틈을 먼저 알아보게 돼요. 정밀부는 곤두선 기운을 가라앉혀, 부딪힘은 줄고 꼼꼼한 눈은 더 밝아지도록 돕는 부적이에요."),
    "천살": ("질서부", "천살이 들어오는 날, 일이 순서대로 이어지도록 돕는 부적이에요.",
        "오늘은 천살이 들어오는 날이에요. 하늘의 일처럼 뜻대로만 되지 않는 기운이라 답답할 수 있지만, 차례를 따르면 일이 제자리를 찾아요. 질서부는 막힌 기운을 차례로 풀어, 조급함은 가라앉고 일은 순서대로 이어지도록 돕는 부적이에요."),
}
# 이름(한글 읽기) → 한자. 화면에는 '화광부 花光符'처럼 같이 쓴다.
NAME_HANJA: dict[str, str] = {
    "개로부": "開路符", "화광부": "花光符", "절용부": "節用符", "진면부": "眞面符", "선봉부": "先鋒符", "안좌부": "安座符",
    "순행부": "順行符", "세공부": "細工符", "정돈부": "整頓符", "결단부": "決斷符", "정밀부": "精密符", "질서부": "秩序符",
    "재고부": "財庫符", "수재부": "守財符", "화합부": "和合符", "신언부": "愼言符", "선수부": "先手符", "완결부": "完結符",
}
def text_for(kind: str, domain: str, shinsal: str | None, direction: str) -> tuple[str, str, str]:
    """(이름, 홈 한 줄, 전체 글). 어떤 명세가 와도 빈 값을 내지 않는다."""
    if kind == "domain" and (domain, direction) in DOMAIN_TEXT:
        return DOMAIN_TEXT[(domain, direction)]
    return SHINSAL_TEXT.get(shinsal or "", SHINSAL_TEXT["지살"])


def hanja_of(name: str) -> str:
    """이름의 한자 표기. 모르는 이름이면 빈 값(화면은 한글 이름만 쓴다)."""
    return NAME_HANJA.get(name, "")


def tone_of(grade: str) -> str:
    return "good" if grade in GOOD_GRADES else ("caution" if grade in BAD_GRADES else "neutral")


def seed_of(account_key: str, d: date) -> int:
    """같은 날 같은 계정이면 같은 그림이 되도록 날짜·계정에서 만든 시드."""
    return int(hashlib.md5(f"talisman|{account_key}|{d.isoformat()}".encode("utf-8")).hexdigest()[:8], 16)


def pick(*, shinsal_name: str | None, grade: str, domain_note: dict | None,
         luck_element: str, account_key: str, d: date) -> dict:
    """그날의 부적 명세. 화면이 이 값만으로 그림을 그린다."""
    element = _ELEMENT[luck_element]
    seed = seed_of(account_key, d)
    if domain_note:
        domain = _DOMAIN.get(domain_note["domain"])
        direction = "good" if domain_note["kind"] == "좋음" else "caution"
        if domain and (domain, direction) in DOMAIN_PARTS:
            name, short, desc = text_for("domain", domain, None, direction)
            return {"version": SPEC_VERSION, "kind": "domain", "domain": domain, "shinsal": None,
                    "dir": direction, "element": element, "layout": "dense",
                    "keys": list(DOMAIN_PARTS[(domain, direction)]), "seed": seed, "name": name,
                    "hanja": hanja_of(name), "short": short, "desc": desc}
    name = shinsal_name if shinsal_name in SHINSAL_PARTS else "지살"   # 일주가 없을 때만 닿는 안전장치
    tone = tone_of(grade)
    sname, sshort, sdesc = text_for("shinsal", "", name, tone)
    return {"version": SPEC_VERSION, "kind": "shinsal", "domain": _SHINSAL_DOMAIN.get(name, "work"), "shinsal": name,
            "dir": tone, "element": element, "layout": "simple" if tone == "neutral" else "dense",
            "keys": list(SHINSAL_PARTS[name]), "seed": seed, "name": sname, "hanja": hanja_of(sname),
            "short": sshort, "desc": sdesc}


def for_day(core, *, grade: str, domain_note: dict | None, luck_element: str, account_key: str, d: date) -> dict:
    """daily.py 가 부르는 입구. 신살 이름은 일지 기준(daily_shinsal 과 같은 판정)."""
    return pick(shinsal_name=daily_shinsal.name_of(core, d), grade=grade, domain_note=domain_note,
                luck_element=luck_element, account_key=account_key, d=d)
