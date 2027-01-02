"""코디 추천 새 엔진(겨울). 조사 규칙과 2026-12-20 정오님 검토 기준을 코드로 옮긴 것.

로그인한 모두에게 보인다(12/29 공개). DALHA_CODI_LOOKS=off 면 끈다. 켜도 기존 fashion_v2 응답은 바꾸지 않고 daily_fortune.codi_looks 로만 나간다.

규칙
1. 행운 색은 옷에 그대로 칠하지 않는다. wear_colors.json 의 옷 색으로 바꾸고, 표에 없는 옷에는 쓰지 않는다.
2. 색 있는 색은 큰 자리(상의·카디건·겉옷·바지) 한 곳에만. 둘째는 가방·넥타이 같은 작은 자리거나 생략.
3. 겉옷·바지·정장은 무채색이나 가라앉은 색만(표가 막는다). 구두·부츠에는 행운 색을 넣지 않는다(검정이 기본, 어울리면 갈색 → 14).
4. 튀는 색은 남성 35세 이상·누구나 50세 이상이면 겉옷 안 상의까지만.
5. 남성 넥타이에 녹색 계열을 쓰지 않는다(표에 값이 없다).
6. 같은 날 같은 사람은 늘 같은 결과, 이틀 연속 같은 옷은 피한다.
7. 평일은 캐주얼·오피스 캐주얼·정장, 주말·공휴일은 캐주얼 하나.
8. 머플러·캡(12/21): 색의 화려함을 먼저 본다(10/11 결정, 12/21 정오님 재확인).
   무난한 색(바탕·가라앉은 색·차분한 색)은 큰 옷이 먼저고 머플러·캡은 둘째 색 자리다.
   튀는 색(옷 색 표 loud: 레드·코랄·핑크)은 머플러·캡이 있으면 그쪽이 먼저다.
   근거: 사진 자료에서 머플러·스카프 17개 중 색 있는 것 4, 캡 42개 중 7(대부분 무채색이라 소품은 기본이 무채색).
9. 정장이 아닌 재킷(블레이저·체크 재킷)은 바지와 눈에 띄게 다른 색으로 입는다(12/24 정오님: 오피스 캐주얼이 정장과 너무 비슷하다).
10. 남성 겨울에 베이지가 행운 색이면 열 번에 일곱 번쯤은 면바지에 먼저 넣고 겉옷은 짙은 색으로 둔다(12/29 정오님).
    나머지는 예전처럼 베이지 코트도 나온다. 슬랙스에는 베이지를 쓰지 않는다. 일곱 번은 자료가 아니라 어림한 값이다.
11. 남성 겨울 바지는 차림마다 다르다: 캐주얼은 청바지·면바지, 오피스 캐주얼은 면바지·슬랙스, 정장은 정장 바지(12/29 정오님).
12. 남성 정장 코트는 낮 최고 체감 5도 미만이면 늘 헤링본 머플러를 한다. 길게 늘어뜨린다(12/29 정오님).
    색: 옷에 못 넣은 행운 색이 먼저(튀는 색은 SCARF_CALM 의 비슷한 차분한 색으로), 없으면 무난한 색(차콜·그레이·네이비·와인·카멜).
    5~9도에는 행운 색이 빠질 때만 한다(두 색이 다 빠지면 늘, 한 색이면 하루걸러).
13. 같은 날 캐주얼과 오피스 캐주얼은 겉옷이 다르다. 겉옷이 같을 수밖에 없으면 바지라도 다르다(12/29 정오님).
    남성 캐주얼은 낮 최고 체감 5도 미만이면 코트 대신 패딩·무스탕, 5~8도에는 패딩·퀼팅 재킷이 주이고 코트는 가끔.
14. 구두·부츠·로퍼는 검정과 갈색 가운데 옷 색과 어울리는 쪽(12/29 정오님). 갈색은 서너 번에 한 번쯤이다(사진 자료 35켤레 중 6켤레보다 조금 자주).
    행운 색에 붉은 계열이나 갈색 계열(RED_FAMILY)이 있으면 웬만하면 갈색. 검정 바지·검정 정장에는 늘 검정.
    벨트와 토트백은 구두와 같은 색이고, 행운 색이 아닌 가방도 구두에 맞춘다.
15. 플리스는 아이보리·베이지 같은 밝은 색이 기본이다. 차콜·네이비·검정은 털 느낌이 안 보여 쓰지 않는다(12/30 정오님).
16. 정장 위 코트는 정장과 눈에 띄게 다른 색으로 입는다. 짙은 정장에는 그레이·카멜·베이지 코트, 그레이 정장에는 블랙·차콜·네이비 코트. 행운 색이 코트에 없는 날은 COAT_FOR 비율로 고른다(12/31 정오님).
    블랙 코트에는 그레이 정장, 차콜도 조금(차콜은 한 단계 연하게). 네이비 정장에는 그레이·카멜 코트, 블랙은 안 쓴다.
"""
from __future__ import annotations

from datetime import date
import hashlib
import json
import os
from pathlib import Path

from fashion_v2.look_catalog import CASUAL_PUFFER, TPOS, age_band, outfits_for as winter_outfits_for
from fashion_v2.season_catalog import SEASON_OUTFITS

VERSION = "codi-looks-winter-1"
WEAR = {k: v for k, v in json.loads(Path(__file__).with_name("wear_colors.json").read_text(encoding="utf-8")).items()
        if not k.startswith("_")}
TPO_LABELS = {"casual": "캐주얼", "business_casual": "오피스 캐주얼", "business_formal": "정장"}
DEFAULT_WEEKDAY_TPO = "business_casual"
SUITS = {"suit", "suit_ss"}
SEASON_KINDS = {"trench", "light", "jacket_ss", "suit_ss", "slacks_ss", "chino", "shorts", "tee", "polo", "shirt_ss", "skirt", "dress_ss"}
BIG = {"over", "outer", "top", "bottom", "suit"}
WINTER_MAX_C = 12   # 낮 최고 체감온도가 이보다 높으면 겨울 묶음 대신 봄·가을 묶음을 쓴다
SPRING_MAX_C = 23   # 이보다 높으면 여름 묶음(아직 켜지 않음)
SPRING_ON = True    # 12/30 정오님 확인: 봄·가을 새 그림 23장을 켰다

# 우주항공청 월력요항(2026, 2027)의 공휴일과 대체공휴일. 임시공휴일이 정해지면 여기에 더한다.
HOLIDAYS = {
    "2026-12-25",
    "2027-01-01", "2027-02-06", "2027-02-07", "2027-02-08", "2027-02-09", "2027-03-01", "2027-05-01", "2027-05-03",
    "2027-05-05", "2027-05-13", "2027-06-06", "2027-07-17", "2027-07-19", "2027-08-15", "2027-08-16",
    "2027-09-14", "2027-09-15", "2027-09-16", "2027-10-03", "2027-10-04", "2027-10-09", "2027-10-11",
    "2027-12-25", "2027-12-27",
}

# 행운 색이 아닌 자리의 바탕색. 앞에 있을수록 먼저 쓴다. (옷 색 표의 색 이름)
BASES = {
    "coat": ("charcoal", "black", "navy", "gray"), "puffer": ("black", "charcoal", "navy"), "shearling": ("brown",),
    "fleece": ("ivory", "beige", "light_gray", "brown"),
    "quilted": ("charcoal", "navy", "black"), "jacket": ("charcoal", "navy"), "suit": ("charcoal", "navy", "gray"),
    "cardigan": ("charcoal", "gray", "navy"), "dress": ("charcoal", "black"),
    "knit": ("white", "ivory", "light_gray"), "turtleneck": ("ivory", "light_gray", "charcoal"), "hood": ("light_gray", "white"),
    "vest": ("gray", "navy", "charcoal"), "shirt": ("white",), "blouse": ("white", "ivory"),
    "slacks": ("charcoal", "black", "gray"), "cotton": ("charcoal", "black"), "denim": ("denim", "navy"),
    "tie": ("navy", "burgundy", "charcoal"), "bag": ("black",), "leather": ("black",), "sneaker": ("white", "black", "gray"),
    "check": ("brown", "gray", "navy", "charcoal"), "chino_w": ("beige", "charcoal", "gray", "navy"), "leather_sneaker": ("white", "black"),
    "scarf": ("charcoal", "gray", "ivory"), "cap": ("black", "navy", "beige"),
    # 봄·여름(12/23 초안, season_catalog 용)
    "trench": ("beige", "navy", "khaki", "charcoal"), "light": ("navy", "beige", "olive", "charcoal"), "denim_jacket": ("denim",),
    "jacket_ss": ("navy", "beige", "charcoal", "gray"), "suit_ss": ("navy", "charcoal", "gray"),
    "slacks_ss": ("charcoal", "beige", "navy", "black", "gray"), "chino": ("beige", "charcoal", "navy", "white"), "shorts": ("beige", "navy", "gray", "black"),
    "denim_mid": ("denim",), "denim_light": ("denim",), "denim_raw": ("denim", "black", "navy"), "tee": ("white", "ivory", "light_gray", "navy"), "polo": ("white", "navy", "ivory"), "shirt_ss": ("white", "ivory"),
    "skirt": ("black", "navy", "beige", "white"), "dress_ss": ("navy", "ivory", "black"),
}
# 자리 선호(공식집 2절: 상의 → 아우터 → 작은 자리)
PREFER = {
    "color": {"top": 34, "outer": 26, "tie": 24, "bag": 16, "scarf": 14, "cap": 12},
    "muted": {"outer": 32, "over": 32, "bottom": 30, "top": 16, "tie": 18, "bag": 14, "scarf": 10, "cap": 8},
    "base": {"over": 26, "outer": 24, "suit": 28, "top": 22, "bottom": 16, "tie": 12, "scarf": 10, "bag": 8, "shoes": 8, "cap": 6},
}
LOUD_TO_SMALL = 30
SUIT_LIKE = 300   # 재킷과 바지가 정장처럼 붙는 배치는 다른 길이 있는 한 고르지 않는다
SAME_TONE = 22    # 겉옷과 바지 색이 이보다 가까우면 같은 색으로 본다
JACKET_APART = 45   # 재킷과 슬랙스는 이만큼 달라야 정장 한 벌로 안 보인다
COAT_SUIT = 50    # 코트와 정장 색은 이만큼은 달라야 한 덩어리로 안 보인다(블랙 코트와 차콜 정장이 39)
# 블랙 코트에는 그레이 정장, 차콜도 조금(12/31 정오님: 네이비 정장에 블랙 코트는 안 어울린다). 차콜은 한 단계 연하게 칠해 코트와 구분한다
UNDER_BLACK = {"charcoal": "#4D4F56"}
UNDER_BLACK_TURN = ("gray",) * 4 + ("charcoal",)   # 다섯 번 가운데 나오는 몫
# 행운 색이 코트에 가지 않은 날, 정장 색마다 걸치는 코트 색의 비율(%). 12/31 정오님: 자료를 모아 비율대로.
# 실제 차림을 센 것이 바탕이고, 그림에서 정장과 겹쳐 보이는 짝(네이비+블랙·네이비·차콜 등)은 뺐다. 표본이 작아 5% 단위로 다듬었다
COAT_FOR = {
    "navy": {"gray": 45, "camel": 20, "beige": 15, "brown": 15, "olive": 5},
    "gray": {"black": 35, "charcoal": 30, "navy": 20, "beige": 10, "brown": 5},
    "charcoal": {"gray": 50, "beige": 20, "black": 15, "camel": 15},
}
PUFFER_SUIT = 30  # 롱패딩은 어두운 색뿐이고 천이 달라 블랙과 차콜까지는 둔다
CAP_CROWN = "#EAE3D3"   # 투톤 캡 앞판 크림(12/22 정오님 검토: 챙만 색, 앞판 크림이 요즘 유행)     # 튀는 색은 머플러·캡에 먼저(큰 옷보다 앞서게)
BEIGE_PANTS = 7   # 베이지를 면바지에 먼저 넣는 비율(열 번 가운데)
SCARF_OF = {"m-suit-coat": "m-suit-coat-scarf", "m-suit-coat-derby": "m-suit-coat-derby-scarf"}   # 머플러를 한 판
COAT_MAX_C = 9   # 코트를 입는 온도(look_catalog.COAT)
COLD_C = 5   # 패딩·머플러를 꺼내는 추위
SCARF_MAX_C = COLD_C   # 이보다 추우면 늘 머플러(옷차림 안내의 '4도 이하 목도리'와 패딩 기준에 맞춤)
# 정장 머플러로 튀는 색은 비슷한 차분한 색으로 바꾼다(12/29 정오님). 오행이 같은 색끼리만
SCARF_CALM = {"red": "burgundy", "pink": "burgundy", "coral": "rust", "terracotta": "brown", "lavender": "plum", "sky": "denim",
              "butter": "camel", "mustard": "camel", "white": "light_gray"}
SCARF_NEUTRAL = ("charcoal", "gray", "navy", "burgundy", "camel")
CHINO_KINDS = {"cotton", "chino_w"}
LIGHT = {"white", "ivory", "light_gray", "beige"}


BLACK_SHOE, BROWN_SHOE, DARK_BROWN_SHOE = ("블랙", "#22252B"), ("브라운", "#6B4630"), ("다크 브라운", "#5E3F2D")
WARM = {"beige", "ivory", "camel", "brown", "khaki", "olive"}
RED_FAMILY = {"brown", "red", "burgundy", "plum", "rust", "terracotta"}   # 이 행운 색이면 구두는 웬만하면 갈색
# 갈색 구두가 나오는 비율(열 번 가운데): 붉은 계열 행운 색, 잘 어울리는 옷, 어울리는 옷, 무난한 차콜·그레이
BROWN_LUCKY, BROWN_BEST, BROWN_OK, BROWN_PLAIN = 9, 5, 2, 0


def outfits_for(gender, tpo, age, apparent_c=None):
    if apparent_c is None or apparent_c < WINTER_MAX_C:
        return winter_outfits_for(gender, tpo, age)
    band = age_band(age)
    return [o for o in SEASON_OUTFITS if o["gender"] == gender and band in o["uses"].get(tpo, ())]


def _seed(*parts) -> int:
    return int(hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:12], 16)


def _rgb(hex_):
    return [int(hex_[i:i + 2], 16) for i in (1, 3, 5)]


def _lum(hex_):
    r, g, b = _rgb(hex_)
    return .2126 * r + .7152 * g + .0722 * b


def _far(a, b):
    return sum((x - y) ** 2 for x, y in zip(_rgb(a), _rgb(b))) ** .5


def wear_color(key: str, kind: str, gender: str, age: int | None):
    """행운 색 key 를 kind 옷에 쓸 때의 (이름, 색). 쓰면 안 되면 None."""
    table = WEAR.get(key)
    if not table or kind == "leather":
        return None
    older = age is not None and age >= 40
    if kind == "turtleneck":
        value = table.get("turtleneck") or table.get("knit_m") or table.get("knit")
    elif kind == "knit":
        value = (table.get("knit_m") if gender == "male" else None) or table.get("knit")
    elif kind == "denim":
        value = table.get("denim_dark") if gender == "male" and not older or "denim" not in table else table.get("denim")
    elif kind == "scarf":   # 머플러: 따로 정한 값이 없으면 니트 색을 쓴다
        value = table.get("scarf") or table.get("knit")
    elif kind == "cap":     # 캡: 따로 정한 값이 없으면 후드티·니트 색을 쓴다
        value = table.get("cap") or table.get("hood") or table.get("knit")
    elif kind == "cotton" and key == "beige" and gender == "male":   # 캐주얼 면바지도 행운 색이 베이지면 베이지로
        value = table.get("chino")
    elif kind == "chino_w":   # 겨울 면바지(오피스 캐주얼): 봄가을 면바지 색 중 흰색과 색 있는 색은 뺀다
        value = None if key == "white" or table["group"] == "color" else table.get("chino")
    elif kind == "leather_sneaker":   # 점잖은 가죽 스니커즈는 흰색·검정만
        value = table.get("sneaker") if key in {"white", "black"} else None
    else:
        value = table.get(kind)
    if kind == "bag" and gender == "male":
        return None
    return tuple(value) if value else None


def _loud_blocked(key, slot, gender, age):
    if not WEAR[key].get("loud") or age is None:
        return False
    if not ((gender == "male" and age >= 35) or age >= 50):
        return False
    return slot not in {"top", "tie", "bag", "scarf", "cap"}


def _seats(outfit):
    """색을 넣을 자리. 정장 재킷과 바지는 한 자리다."""
    seats = {}
    for part in outfit["parts"]:
        slot = "suit" if part["kind"] in SUITS else part["slot"]
        seats.setdefault(slot, part["kind"])
    return seats


def _choices(key, seats, gender, age):
    result = [None]
    for slot, kind in seats.items():
        value = wear_color(key, kind, gender, age)
        if value and not _loud_blocked(key, slot, gender, age):
            result.append((slot, kind, value))
    return result


def _base_options(kind, gender, age, seed):
    result = []
    for order, key in enumerate(BASES[kind]):
        if kind == "leather":
            value = ("블랙", "#22252B")
        else:
            value = wear_color(key, kind, gender, age)
        if value:
            result.append((order, key, value))
    if kind == "sneaker":   # 가을·겨울 사례 160켤레: 흰 38, 검정 33, 회색 19%
        roll = seed % 90
        first = "white" if roll < 38 else "black" if roll < 71 else "gray"
        result = [(0 if k == first else 2, k, v) for _, k, v in result]
    return result


def _adjacent(colors, season=False):
    """겹쳐 보이는 옷끼리 구분되는지, 어울리지 않는 짝인지."""
    score = 0
    pairs = (("over", "suit"), ("over", "outer"), ("outer", "top"), ("suit", "top"), ("over", "top"), ("tie", "top"), ("tie", "suit"),
             ("scarf", "outer"), ("scarf", "over"), ("scarf", "top"), ("cap", "outer"), ("cap", "top"))
    for a, b in pairs:
        if a in colors and b in colors:
            gap = _far(colors[a][1], colors[b][1])
            if gap < 14:
                score -= 40 if "top" in (a, b) or "tie" in (a, b) else 14
            elif gap < 30:
                score -= 10
    lower = colors.get("bottom") or colors.get("suit")
    outer = colors.get("over") or colors.get("outer")
    if lower and outer and _far(lower[1], outer[1]) < 10 and "suit" not in colors:
        score -= 8   # 위아래가 똑같은 색이면 밋밋하다
    keys = {slot: value[0] for slot, value in colors.items()}
    if not season and keys.get("bottom") == "beige" and "beige" in (keys.get("over"), keys.get("outer")):
        score -= 40   # 겨울에 베이지 겉옷과 베이지 바지를 같이 입지 않는다
    big = {keys.get(s) for s in ("over", "outer", "top", "bottom", "suit")}
    if {"brown", "black"} <= big or {"navy", "black"} <= big or {"camel", "gray"} <= big:
        score -= 5
    if {"olive", "pink"} <= big or {"olive", "coral"} <= big or {"olive", "red"} <= big:
        score -= 16
    top = colors.get("top")
    if season and top and lower and not outer and "suit" not in colors:   # 겉옷 없는 봄여름: 위아래가 구분되고 둘 다 밝지 않게(공식집 1절 5)
        gap = _far(top[1], lower[1])
        score -= 30 if gap < 30 else 12 if gap < 55 else 0
        score -= 14 if _lum(top[1]) > 185 and _lum(lower[1]) > 185 else 0
    if season and lower and outer and "suit" not in colors and _far(lower[1], outer[1]) < 20:
        score -= 22   # 봄여름은 겉옷과 바지가 같은 베이지·네이비로 붙지 않게
    if season and "red" in keys.values() and {"sage", "forest", "olive"} & set(keys.values()):
        score -= 120   # 빨강과 초록이 한 벌에 같이 보이지 않게
    if top and outer and _lum(outer[1]) < 110 and _lum(top[1]) < 70:
        score -= 6   # 어두운 겉옷 안 상의는 조금 밝은 편이 낫다
    return score


def _suit_shade(colors, seats):
    """블랙 코트를 걸치면 차콜 정장을 한 단계 연하게."""
    if seats.get("over") == "puffer" or colors.get("over", ("",))[0] != "black" or colors.get("suit", ("",))[0] not in UNDER_BLACK:
        return colors
    key = colors["suit"][0]
    return {**colors, "suit": (key, UNDER_BLACK[key])}


def _coat_for(colors, seats, seed):
    """행운 색이 코트에 가지 않은 날, 정장 위에 걸칠 코트 색. COAT_FOR 의 비율로 뽑는다."""
    used = {key for key, _ in colors.values()}
    share = {key: part for key, part in COAT_FOR.get(colors["suit"][0], COAT_FOR["gray"]).items()
             if not (key == "camel" and used & {"gray", "mid_gray"})   # 카멜과 그레이는 한 벌에 같이 안 쓴다
             and not _looks_like_suit({**colors, "over": (key, WEAR[key]["coat"][1])}, seats)}
    roll = _seed(seed, "coat for") % sum(share.values())
    for key, part in share.items():
        roll -= part
        if roll < 0:
            return key


def _looks_like_suit(colors, seats):
    """정장이 아닌데 재킷과 바지가 한 벌처럼 보이면 True. 청바지는 천이 달라 조금 가까워도 된다.
    정장은 위에 입은 코트가 정장 색과 가까우면 True(12/31 정오님: 코트와 수트 색이 겹쳐 보인다)."""
    if "suit" in colors:
        if _suit_shade(colors, seats) is not colors:
            return False   # 연하게 칠해서 구분된다
        near = PUFFER_SUIT if seats.get("over") == "puffer" else COAT_SUIT
        return "over" in colors and _far(colors["over"][1], colors["suit"][1]) < near
    if "bottom" not in colors:
        return False
    outer = "over" if "over" in colors else "outer"
    if outer in colors and _far(colors[outer][1], colors["bottom"][1]) < SAME_TONE:
        return True   # 12/30 정오님: 코트든 패딩이든 겉옷과 바지가 똑같은 색이면 이상하다
    if seats.get("outer") not in {"jacket", "check"} or "outer" not in colors:
        return False
    return _far(colors["outer"][1], colors["bottom"][1]) < (25 if seats["bottom"].startswith("denim") else JACKET_APART)


def compose(outfit, key_a, key_b, gender, age, seed, beige_pants=False):
    """한 벌에 두 색을 놓는다. 점수가 가장 높은 배치 하나를 돌려준다. beige_pants 면 베이지는 바지에만 놓는다."""
    seats = _seats(outfit)
    season = any(kind in SEASON_KINDS for kind in seats.values())
    best, turn = None, UNDER_BLACK_TURN[_seed(seed, "under black") % len(UNDER_BLACK_TURN)]
    for ca in _choices(key_a, seats, gender, age):
        for cb in _choices(key_b, seats, gender, age):
            if ca and cb and ca[0] == cb[0]:
                continue
            if beige_pants and any(k == "beige" and (not c or c[0] != "bottom") for k, c in ((key_a, ca), (key_b, cb))):
                continue
            placed = {}
            score = 0
            chromatic_big = 0
            for role, key, choice in (("A", key_a, ca), ("B", key_b, cb)):
                if not choice:
                    continue
                slot, kind, value = choice
                group = WEAR[key]["group"]
                score += (100 if role == "A" else 62) + PREFER[group].get(slot, 0)
                if slot in {"scarf", "cap"} and WEAR[key].get("loud"):
                    score += LOUD_TO_SMALL   # 튀는 색은 소품 한 점으로
                if group == "base" and key in LIGHT and slot == "top":
                    score += 10
                if kind.startswith("denim") and key == "denim":
                    score += 16
                if group == "color" and slot in BIG:
                    chromatic_big += 1
                if gender == "male" and age is not None and age >= 40 and group == "color" and slot == "top" \
                        and _lum(value[1]) > 160 and kind not in {"shirt"}:
                    score -= 14   # 40대 이상 남성의 파스텔 니트는 뒤로
                placed[slot] = (key, value[1], value[0], role)
            if chromatic_big > 1:
                continue
            colors = {slot: (v[0], v[1]) for slot, v in placed.items()}
            names = {slot: v[2] for slot, v in placed.items()}
            # 남은 자리는 바탕색. 겉에서 안으로, 앞에서 정한 색과 맞춰 고른다.
            # 정장 색은 네이비·차콜·그레이가 고르게 나오도록 먼저 정하고 코트를 맞춘다.
            for slot, kind in sorted(seats.items(), key=lambda s: s[0] != "suit"):
                if slot in colors:
                    continue
                pick = None
                options = list(_base_options(kind, gender, age, seed))
                if slot == "over" and kind == "coat" and "suit" in colors:
                    key = _coat_for(colors, seats, seed)
                    options = [(0, key, wear_color(key, kind, gender, age))]
                for order, key, value in options:
                    trial = _suit_shade({**colors, slot: (key, value[1])}, seats)
                    spread = _seed(seed, slot, key) % (30 if kind in SUITS else 17 if kind in SEASON_KINDS or kind == "fleece" else 7)
                    value_score = _adjacent(trial, season) - (0 if kind in SUITS else order * 4) - spread
                    value_score -= SUIT_LIKE * _looks_like_suit(trial, seats)
                    if "suit" in trial and seats.get("over") != "puffer" and trial.get("over", ("",))[0] == "black":
                        value_score += 60 * (trial["suit"][0] == turn) if slot == "suit" else 0
                    if slot == "suit" and "over" in seats and "over" not in colors:   # 어떤 겉옷과도 겹치는 정장 색은 고르지 않는다
                        value_score -= SUIT_LIKE * all(_looks_like_suit({**trial, "over": (k, v[1])}, seats) for _, k, v in _base_options(seats["over"], gender, age, seed))
                    if pick is None or value_score > pick[0]:
                        pick = (value_score, key, value)
                colors[slot] = (pick[1], pick[2][1])
                names[slot] = pick[2][0]
            colors = _suit_shade(colors, seats)
            score += _adjacent(colors, season) - SUIT_LIKE * _looks_like_suit(colors, seats)
            score -= max(0, len({v[0] for s, v in colors.items() if s not in {"shoes", "bag"}}) - 4) * 10
            if best is None or score > best[0]:
                best = (score, colors, names, {slot: v[3] for slot, v in placed.items()})
    return best


def _pool(outfits, apparent_c, wet, day, user_seed):
    """(입을 수 있는 옷 전체, 오늘 차례인 옷)"""
    def allowed(o):
        low, high = o["temp"]
        return apparent_c is None or ((low is None or apparent_c >= low) and (high is None or apparent_c < high))
    outfits = [o for o in outfits if not o.get("months") or day.month in o["months"]] or outfits
    pool = [o for o in outfits if allowed(o)]
    if not pool:   # 정책 온도에 맞는 옷이 없으면(9~12도 정장 등) 가장 얇은 겉옷을 쓴다
        top = max((o["temp"][1] for o in outfits), default=None)
        pool = [o for o in outfits if o["temp"][1] == top]
    if wet:
        pool = [o for o in pool if o["wet_ok"]] or pool
    pool = sorted(pool, key=lambda o: _seed(user_seed, o["id"]))
    if len(pool) < 2:
        return pool, pool
    turns = 2 if len(pool) >= 4 else len(pool)   # 날마다 후보를 나눠 이틀 연속 같은 옷을 막는다
    return pool, [o for n, o in enumerate(pool) if n % turns == day.toordinal() % turns]


def is_day_off(day: date) -> bool:
    return day.weekday() >= 5 or day.isoformat() in HOLIDAYS


def _best(outfits, key_a, key_b, gender, age, tpo, day, user_seed, beige_pants=False):
    best = None
    for outfit in outfits:
        seed = _seed(user_seed, day.isoformat(), tpo, outfit["id"])
        made = compose(outfit, key_a, key_b, gender, age, seed, beige_pants)
        if made and (best is None or made[0] + seed % 5 > best[0]):
            best = (made[0] + seed % 5, outfit, made)
    return best


def _scarf_colors(colors, roles, key_a, key_b, gender, age, seed):
    """헤링본 머플러의 바탕과 빗살 (이름, 색, 역할)."""
    left = [(*wear_color(SCARF_CALM.get(k, k), "scarf", gender, age), r) for r, k in (("A", key_a), ("B", key_b)) if r not in roles.values()]
    left.sort(key=lambda x: _lum(x[1]))   # 짙은 색이 바탕
    if len(left) == 2:
        return left[0], left[1]
    if left:
        ground = left[0]
    else:   # 무난한 색: 코트·정장과 구분되는 것. 넥타이에 색이 있으면 와인은 뺀다
        coloured = WEAR[colors["tie"][0]]["group"] == "color"
        def score(key):
            value = wear_color(key, "scarf", gender, age)[1]
            near = 100 * (_far(value, colors["over"][1]) < 75) + 40 * (_far(value, colors["suit"][1]) < 30)
            near += 80 * (_far(value, colors["tie"][1]) < 45 and coloured)
            return near + 200 * (coloured and key == "burgundy") + _seed(seed, "scarf", key) % 30
        ground = (*wear_color(min(SCARF_NEUTRAL, key=score), "scarf", gender, age), None)
    # 색이 하나면 빗살은 같은 색의 옅은(밝은 색이면 짙은) 톤
    dark = _lum(ground[1]) < 130
    tone = "#" + "".join(f"{round(v + ((235 if dark else 60) - v) * .2):02X}" for v in _rgb(ground[1]))
    return ground, (ground[0], tone, None)


def _with_scarf(best, outfits, key_a, key_b, gender, age, tpo, day, user_seed, cold):
    """머플러를 할 날이면 (머플러를 한 한 벌, 바탕, 줄무늬), 아니면 (best, None, None)."""
    by_id = {o["id"]: o for o in outfits}
    left = 2 - len(best[2][3])
    turn = (day.toordinal() + _seed(user_seed, "scarf")) % 2
    if not cold and (left == 0 or (left == 1 and turn)):
        return best, None, None
    if best[1]["id"] not in SCARF_OF:   # 롱패딩은 깃이 목을 덮는다. 행운 색이 빠질 때만 코트로 바꾼다
        coats = [by_id[i] for i in SCARF_OF if i in by_id]
        if left == 0 or not coats:
            return best, None, None
        best = _best([coats[day.toordinal() % len(coats)]], key_a, key_b, gender, age, tpo, day, user_seed)
    score, colors, names, roles = best[2]
    colors, names = dict(colors), dict(names)
    ground, stripe = _scarf_colors(colors, roles, key_a, key_b, gender, age, _seed(user_seed, day.isoformat()))
    if "tie" not in roles and WEAR[colors["tie"][0]]["group"] == "color" and (ground[2] or stripe[2]):   # 머플러가 색을 맡으면 넥타이는 무난하게
        key = max(("navy", "charcoal"), key=lambda k: _far(wear_color(k, "tie", gender, age)[1], colors["suit"][1]))
        names["tie"], value = wear_color(key, "tie", gender, age)
        colors["tie"] = (key, value)
    colors["scarf"], names["scarf"] = ("scarf", ground[1]), ground[0]
    roles = {**roles, **({"scarf": ground[2]} if ground[2] else {})}
    return (best[0], by_id[SCARF_OF[best[1]["id"]]], (score, colors, names, roles)), ground, stripe


def leather_color(colors, lucky, seed):
    """구두·부츠·로퍼 색 (이름, 색). 행운 색, 바지, 겉옷 색을 보고 검정이나 갈색을 고른다."""
    key = {slot: value[0] for slot, value in colors.items()}
    outer, lower = key.get("over") or key.get("outer"), key.get("suit") or key.get("bottom")
    red = bool(RED_FAMILY & set(lucky))
    if lower == "black" or (outer == "black" and not red):
        return BLACK_SHOE
    # 짙은 정장·차콜 바지에는 짙은 갈색, 청바지·밝은 바지·카멜 겉옷에는 브라운
    light = "suit" not in key and (lower in WARM or lower == "denim" or outer in {"brown", "camel"})
    if red:
        chance = BROWN_LUCKY
    elif light:
        chance = BROWN_BEST
    elif lower == "navy" or outer in WARM or ("suit" in key and lower != "charcoal"):
        chance = BROWN_OK
    else:
        chance = BROWN_PLAIN
    if seed % 10 >= chance:
        return BLACK_SHOE
    return BROWN_SHOE if light else DARK_BROWN_SHOE


# 플리스 가슴 주머니(12/30 정오님): 털이 아닌 매끈한 천, 몸판보다 진한 색. 표에 없는 색은 짙은 회색
FLEECE_POCKET = {"ivory": "#2F5444", "white": "#2F5444", "sage": "#2F5444", "beige": "#33405A", "camel": "#33405A", "brown": "#3F4A5E"}
POCKET_GRAY = "#45484E"


# 블레이저에 두르는 무늬 스카프(12/30 정오님: 칙칙하지 않게 화려하고 컬러풀하게). (바탕 이름, 바탕, 넓은 띠, 가는 띠, 밝은 띠)
SCARF_PRINTS = (("블루", "#2E4A78", "#D9654F", "#E3A83C", "#F6EFE0"), ("먹색", "#2B2E3A", "#C8622F", "#D9A441", "#F1E8D8"),
                ("그린", "#1F6E68", "#EB8558", "#F2C14E", "#FBF1DF"), ("와인", "#A8304A", "#EFAE48", "#2C5A9A", "#FBF0E2"))
# 행운 색은 스카프에서만 옷보다 맑은 색으로 쓴다
SCARF_BRIGHT = {"red": ("레드", "#C23B3F"), "coral": ("코랄", "#E0705A"), "pink": ("핑크", "#E79AAE"), "burgundy": ("와인", "#8E2F47"), "plum": ("플럼", "#7A4372"),
                "lavender": ("라벤더", "#B79AD6"), "sky": ("하늘색", "#8FC0E0"), "denim": ("블루", "#3E6C9E"), "navy": ("네이비", "#263A66"), "teal": ("청록", "#1F6E78"),
                "forest": ("그린", "#1F6650"), "sage": ("세이지", "#8FAE86"), "olive": ("올리브", "#6F6D38"), "khaki": ("카키", "#B4A06A"), "mustard": ("머스터드", "#DFA53A"),
                "butter": ("크림 옐로", "#F2DC94"), "camel": ("카멜", "#C79A5C"), "rust": ("브릭", "#B4532F"), "terracotta": ("테라코타", "#C9653F"), "brown": ("브라운", "#6B4630"),
                "beige": ("베이지", "#E3CFA8"), "ivory": ("아이보리", "#F6EFE0"), "white": ("화이트", "#FBF8F0"), "charcoal": ("먹색", "#3A3D46"), "black": ("블랙", "#2B2E3A"),
                "gray": ("그레이", "#9B9DA1"), "mid_gray": ("그레이", "#85888C"), "light_gray": ("연회색", "#C9CBCD")}


def scarf_print(lucky, outer, top, seed):
    """무늬 스카프의 네 색. lucky: 스카프에 넣을 [(행운 색, 역할)] → (칸별 색, [(이름, 색, 역할)], 바탕 이름)
    짙은 행운 색은 바탕, 밝은 색은 넓은 띠, 아주 옅은 색은 밝은 띠. 바탕은 재킷과 뚜렷이 다른 것으로 고른다."""
    slots, used = {}, []
    for key, role in lucky:
        name, value = SCARF_BRIGHT[key]
        first = "scarf" if _lum(value) < 115 else "print_c" if _lum(value) > 212 else "print_a"
        slot = next(s for s in (first, "print_a", "print_b") if s not in slots)
        slots[slot] = value; used.append((name, value, role))
    def score(item):
        n, (_, ground, *bands) = item
        ground = slots.get("scarf", ground)
        near = 100 * (_far(ground, outer) < 60) + 40 * (_far(ground, top) < 45)
        rest = [slots.get(s, v) for s, v in zip(("print_a", "print_b", "print_c"), bands)]
        near += sum(60 * (_far(v, w) < 60) for i, v in enumerate([ground, *rest]) for w in rest[i:])
        return near + _seed(seed, "print", n) % 30
    name, *values = min(enumerate(SCARF_PRINTS), key=score)[1]
    return {s: slots.get(s, v) for s, v in zip(("scarf", "print_a", "print_b", "print_c"), values)}, used, name


def cotton_belt(value):
    """면바지에 매는 벨트: 밝은 바지엔 갈색, 어두운 바지엔 검정(운동화 색은 따르지 않는다)"""
    return "#5A3724" if _lum(value) >= 130 else "#26282D"


# 체크 재킷은 무늬가 두 가지다(12/31 정오님: 둘 다 좋다, 작은 체크 네이비만 뺀다). 옷 바탕색은 wear_colors.json(글렌 체크 기준)
# 글렌 체크의 줄 색: 가라앉은 색끼리. 밝은 천은 짙은 줄, 짙은 천은 탁한 베이지·브라운 줄
CHECK_LINE = {"brown": "#92785F", "camel": "#574230", "gray": "#4E4B4B", "mid_gray": "#464444", "navy": "#75675A", "charcoal": "#7A756F", "olive": "#38372B"}
GLEN = "-glen"    # 글렌 체크 그림 이름 끝
# 작은 체크의 바탕색. 네이비는 줄이 세게 부딪혀 없다
SMALL_CHECK = {"brown": "#6B5444", "camel": "#9A7C58", "gray": "#7C7F84", "mid_gray": "#6E7176", "charcoal": "#46484E", "olive": "#5F5C49"}


def small_check_line(value):
    """작은 체크의 줄 색(12/30 정오님). 갈색·카멜·회색은 같은 색의 진한 줄, 카키는 베이지 줄, 차콜은 연회색 줄."""
    r, g, b = _rgb(value)
    line, part = ((0, 0, 0), .50) if _lum(value) >= 100 or r - g > 10 else ((198, 184, 150), .62) if g > b + 8 else ((195, 194, 192), .62)
    return "#" + "".join(f"{round(v + (w - v) * part):02X}" for v, w in zip((r, g, b), line))


def _outermost(outfit):
    """맨 겉에 입는 옷의 종류(코트·패딩·퀼팅·재킷…)."""
    return next((p["kind"] for slot in ("over", "outer") for p in outfit["parts"] if p["slot"] == slot), None)


def _bottom(outfit):
    return next((p["label"] for p in outfit["parts"] if p["slot"] == "bottom"), None)


def _narrow(today, every, *rules):
    """앞의 조건부터 맞는 옷만 남긴다. 오늘 차례에서 먼저 찾고(이틀 연속 같은 옷을 막으려고), 없으면 다른 옷까지 본다."""
    for group in (today, every):
        for rule in rules:
            kept = [o for o in group if rule(o)]
            if kept:
                return kept, [o for o in every if rule(o)]
    return today, every


def build_look(gender, age, tpo, key_a, key_b, day, user_seed, apparent_c=None, wet=False, beside=None):
    """beside: 같은 날 먼저 고른 다른 차림. 그것과 겹치지 않게 고른다."""
    wearable = outfits_for(gender, tpo, age, apparent_c)
    every, today = _pool([o for o in wearable if o["id"] not in SCARF_OF.values()], apparent_c, wet, day, f"{user_seed}|{tpo}")
    if gender == "male" and tpo == "casual" and apparent_c is not None and apparent_c < CASUAL_PUFFER[1]:
        plain = [o for o in every if _outermost(o) != "coat"]
        coat_day = _seed(user_seed, day.isoformat(), "coat") % 4 == 0   # 5~8도에는 코트도 가끔
        if len(plain) > 2 and (apparent_c < COLD_C or not coat_day):
            today, every = _narrow(today, plain, lambda o: _outermost(o) != "coat")
    if beside:
        other = next(o for o in outfits_for(gender, "casual", age, apparent_c) if o["id"] == beside["id"])
        today, every = _narrow(today, every, lambda o: _outermost(o) != _outermost(other),
                               lambda o: _bottom(o) != _bottom(other))
        if len(every) > 1:
            today, every = _narrow(today, every, lambda o: o["drawing"] != other["drawing"])
    best = None
    if gender == "male" and "beige" in (key_a, key_b) and _seed(user_seed, day.isoformat(), tpo, "beige") % 10 < BEIGE_PANTS:
        for group in (today, every):   # 오늘 차례인 옷에 면바지가 없으면 다른 옷까지 본다
            chinos = [o for o in group if any(p["slot"] == "bottom" and p["kind"] in CHINO_KINDS for p in o["parts"])]
            made = _best(chinos, key_a, key_b, gender, age, tpo, day, user_seed, True)
            if made and (best is None or len(made[2][3]) > len(best[2][3])):   # 두 행운 색이 다 들어가는 옷을 먼저
                best = made
            if best and len(best[2][3]) == 2:
                break
    best = best or _best(today, key_a, key_b, gender, age, tpo, day, user_seed)
    if best and not best[2][3]:   # 오늘 차례인 옷에 두 색 모두 자리가 없으면 다른 옷까지 본다
        best = _best(every, key_a, key_b, gender, age, tpo, day, user_seed)
    if best is None:
        return None
    stripe = None
    if any(o["id"] in SCARF_OF for o in wearable) and (apparent_c is None or apparent_c < COAT_MAX_C):
        cold = apparent_c is not None and apparent_c < SCARF_MAX_C
        best, _, stripe = _with_scarf(best, wearable, key_a, key_b, gender, age, tpo, day, user_seed, cold)
    _, outfit, (_, colors, names, roles) = best
    names, colors = dict(names), dict(colors)
    for part in outfit["parts"]:
        if part["kind"] == "leather" or (part["kind"] == "bag" and part["slot"] not in roles):
            names[part["slot"]], hex_ = leather_color(colors, (key_a, key_b), _seed(user_seed, day.isoformat(), tpo, "leather"))
            colors[part["slot"]] = ("leather", hex_)
    items = []
    for part in outfit["parts"]:
        seat = "suit" if part["kind"] in SUITS else part["slot"]
        items.append(dict(slot=part["slot"], label=part["label"], color=names[seat], hex=colors[seat][1],
                          lucky=roles.get(seat)))
    used = set(roles.values())
    paint, drawing = {i["slot"]: i["hex"] for i in items}, outfit["drawing"]
    if stripe:   # 빗살에 넣은 행운 색도 쓴 것으로 친다
        paint["scarf_stripe"] = stripe[1]
        if stripe[2]:
            items.append(dict(slot="scarf_stripe", label="머플러 무늬", color=stripe[0], hex=stripe[1], lucky=stripe[2]))
            used.add(stripe[2])
    if outfit.get("check"):
        key = colors["outer"][0]; plain = SMALL_CHECK.get(key)
        if plain and _far(plain, paint["bottom"]) >= JACKET_APART and _seed(user_seed, day.isoformat(), "check") % 2:
            paint["outer"] = plain; paint["check_line"] = small_check_line(plain)
            next(i for i in items if i["slot"] == "outer")["hex"] = plain
            if _lum(paint["check_line"]) < _lum(plain):   # 진한 줄이 덮는 만큼 바탕을 살짝 밝혀, 멀리서 본 색이 이름과 같게
                paint["outer"] = "#" + "".join(f"{min(255, round(v * 1.13)):02X}" for v in _rgb(plain))
        else:
            drawing += GLEN; paint["check_line"] = CHECK_LINE[key]
    if "print" in outfit.get("trim", ()):   # 무늬 스카프: 스카프 자리에 온 행운 색과, 다른 옷에 못 넣은 행운 색을 무늬에 넣는다
        lucky = [(k, r) for r, k in (("A", key_a), ("B", key_b)) if roles.get("scarf") == r or r not in used]
        bands, shown, ground = scarf_print(lucky, paint["outer"], paint["top"], f"{user_seed}|{day.isoformat()}")
        paint.update(bands); item = next(i for i in items if i["slot"] == "scarf")
        item.update(color="·".join(n for n, *_ in shown) + " 무늬" if shown else f"{ground} 무늬", hex=shown[0][1] if shown else bands["scarf"], lucky=shown[0][2] if shown else None)
        for name, value, role in shown[1:]:
            items.append(dict(slot="scarf_stripe", label="스카프 무늬", color=name, hex=value, lucky=role))
        used.update(r for *_, r in shown)
    if "belt" in outfit.get("trim", ()):
        paint["belt"] = cotton_belt(paint["bottom"])
    if "pocket" in outfit.get("trim", ()):
        paint["pocket"] = FLEECE_POCKET.get(colors["outer"][0], POCKET_GRAY)
    if "cap" in colors:   # 투톤 캡: 색 있는 캡은 앞판을 크림으로(요즘 유행), 무채색 캡은 한 색
        paint["cap_crown"] = CAP_CROWN if WEAR[colors["cap"][0]]["group"] != "base" else colors["cap"][1]
    return dict(id=outfit["id"], drawing=drawing, tpo=tpo, tpo_label=TPO_LABELS[tpo], items=items,
                colors=paint, omitted=[r for r in "AB" if r not in used])


def build_codi_looks(gender, age, tone_a, tone_b, day, user_seed, weather=None):
    """화면에 줄 값. 여름 날씨(체감 23도 이상)이거나 모르는 색이면 None."""
    weather = weather or {}
    apparent = weather.get("daytime_apparent_high")
    if apparent is None and day.month not in (12, 1, 2):
        return None
    if apparent is not None and apparent >= (SPRING_MAX_C if SPRING_ON else WINTER_MAX_C):
        return None
    if tone_a["id"] not in WEAR or tone_b["id"] not in WEAR:
        return None
    off = is_day_off(day)
    tpos = ("casual",) if off else TPOS
    wet = bool(weather.get("rainy") or weather.get("snowy"))
    looks = {}
    for t in tpos:   # 캐주얼을 먼저 고르고 오피스 캐주얼은 그것과 다르게
        looks[t] = build_look(gender, age, t, tone_a["id"], tone_b["id"], day, user_seed, apparent, wet,
                              beside=looks.get("casual") if t == "business_casual" else None)
        if wet:   # 비·눈 오는 날: 화면이 회색 운동화를 스웨이드 그림으로 바꾸지 않는다(2027-01-02)
            looks[t]["wet"] = True
    return dict(version=VERSION, day_kind="day_off" if off else "weekday", options=list(tpos),
                default="casual" if off else DEFAULT_WEEKDAY_TPO, age_band=age_band(age),
                apparent_high=apparent,
                lucky=[dict(role=r, id=t["id"], name=t["name"], hex=t["hex"]) for r, t in (("A", tone_a), ("B", tone_b))],
                looks=looks)


def enabled(account_id: str | None) -> bool:
    """12/29 정오님: 로그인한 모두에게 공개. DALHA_CODI_LOOKS=off 로 두면 모두 끈다(급할 때 되돌리는 스위치).
    예전 시험용 값 allowlist 와 DALHA_CODI_LOOKS_ACCOUNTS 는 더 쓰지 않는다."""
    return bool(account_id) and os.getenv("DALHA_CODI_LOOKS", "all").strip().lower() != "off"
