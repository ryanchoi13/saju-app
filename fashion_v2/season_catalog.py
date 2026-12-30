"""봄·가을과 여름 코디 묶음. 봄·가을(낮 체감 12~23도)은 12/30 정오님 확인 뒤 켰다. 여름(23도 이상)은 새 그림이 준비될 때까지 쓰지 않는다.

온도(낮 최고 체감)는 12/30 다시 잡았다: 12도부터 트렌치·바람막이·데님 재킷, 16도부터 맨투맨, 17도부터 얇은 니트, 19도부터 셔츠 한 장, 트렌치는 15도 밑에서만, 카디건만 걸치는 차림은 15도부터. 근거: 10/15 확정 목록(여름 정장 = 재킷+넥타이, 여름 오피스 = 반팔 셔츠+슬랙스),
공식집 v1.7 의 SS 칸(반바지는 주말·캐주얼만, 출근에는 쓰지 않음 · 여성 40대 이상은 긴 하의가 기본).
"""
from __future__ import annotations

SPRING, WARM, SUMMER = (12, 15), (15, 23), (23, None)   # SPRING = 트렌치. 15도부터는 어느 차림에도 외투가 없다
FORMAL_COAT = SPRING   # 12/30 정오님: 추운 날 정장에 외투가 빠지면 이상하다. 15도 밑은 늘 트렌치, 15도부터 정장만
FORMAL = (15, None)   # 여름 정장도 재킷과 넥타이를 갖춘다(10/15)
ALL, YOUNG, OLDER = (20, 30, 40, 50), (20, 30), (40, 50)


# 화면 이름 -> 옷 색 표(wear_colors.json)의 봄여름 칸
KIND = {"트렌치코트": "trench", "싱글 코트": "trench", "바람막이": "light", "셔츠 재킷": "light", "반팔 셔츠": "light", "린넨 셔츠": "light", "데님 재킷": "denim_jacket",
        "블레이저": "jacket_ss", "트위드 재킷": "jacket_ss", "여름 재킷": "jacket_ss", "카디건": "cardigan",
        "정장 재킷": "suit_ss", "정장 바지": "suit_ss", "정장 치마": "suit_ss", "슬랙스": "slacks_ss", "면바지": "chino", "와이드 팬츠": "chino",
        "반바지": "shorts", "청바지": "denim_raw", "와이드 청바지": "denim_raw", "미디 스커트": "skirt", "롱스커트": "skirt", "원피스": "dress_ss",
        "티셔츠": "tee", "반팔 티셔츠": "tee", "맨투맨": "tee", "니트": "tee", "반팔 니트": "tee", "폴로 셔츠": "polo", "반팔 니트 폴로": "polo",
        "셔츠": "shirt_ss", "블라우스": "shirt_ss", "반팔 블라우스": "shirt_ss", "민소매 블라우스": "shirt_ss"}


def _s(drawing, temp, uses, *parts, wet_ok=True):
    def kind(slot, label):
        if slot in ("bag", "tie"):
            return slot
        if slot == "top" and label == "반팔 셔츠":
            return "shirt_ss"
        if slot == "shoes":
            return "sneaker" if label == "운동화" else "leather"
        if slot == "top" and drawing in ("f-suit-knit", "f-cardigan-skirt", "f-trench-denim", "f-trench-slacks", "f-tweed-slacks", "m-trench-slacks", "m-shirtknit-cotton", "m-blazer-chino"):
            return "tee"   # 얇은 니트는 티셔츠와 같은 봄여름 색을 쓴다
        if KIND[label] == "denim_raw":   # 바랜 청바지(캐주얼): 여름·바람막이는 연하게, 맨투맨은 중간 파랑. 나머지는 바래지 않은 청바지
            return {"m-tee-denim": "denim_light", "f-tee-denim": "denim_light", "f-windbreaker-denim": "denim_mid", "m-sweatshirt-denim": "denim_mid", "f-cardigan-denim": "denim_mid", "f-shirt-denim": "denim_mid"}.get(drawing, "denim_raw")
        return KIND[label]
    return dict(id=drawing, drawing=drawing, temp=temp, gender="male" if drawing[0] == "m" else "female", uses=uses, wet_ok=wet_ok,
                parts=[dict(slot=s, label=n, kind=kind(s, n)) for s, n in parts])


_o = lambda n: ("outer", n)
_t = lambda n: ("top", n)
_b = lambda n: ("bottom", n)
_h = lambda n: ("shoes", n)

SEASON_OUTFITS = (
    # 남성 봄·가을
    _s("m-trench-slacks", SPRING, {"business_casual": ALL}, _o("트렌치코트"), _t("니트"), _b("슬랙스"), _h("더비 구두")),
    _s("m-suit-trench", FORMAL_COAT, {"business_formal": ALL}, ("over", "트렌치코트"), _o("정장 재킷"), _t("셔츠"), ("tie", "넥타이"), _b("정장 바지"), _h("구두")),
    _s("m-suit-maccoat", FORMAL_COAT, {"business_formal": (20, 30, 40)}, ("over", "싱글 코트"), _o("정장 재킷"), _t("셔츠"), ("tie", "넥타이"), _b("정장 바지"), _h("구두")),
    _s("m-suit-maccoat-box", FORMAL_COAT, {"business_formal": (50,)}, ("over", "싱글 코트"), _o("정장 재킷"), _t("셔츠"), ("tie", "넥타이"), _b("정장 바지"), _h("구두")),
    _s("m-cardigan-denim", (15, 21), {"casual": ALL, "business_casual": YOUNG}, _o("카디건"), _t("셔츠"), _b("청바지"), _h("로퍼")),
    _s("m-cardigan-slacks", (15, 21), {"business_casual": ALL}, _o("카디건"), _t("셔츠"), _b("슬랙스"), _h("로퍼")),
    _s("m-windbreaker-cotton", (12, 20), {"casual": ALL}, _o("바람막이"), _t("티셔츠"), _b("와이드 팬츠"), _h("운동화")),
    _s("m-shirtjacket-cotton", (14, 23), {"casual": ALL}, _o("셔츠 재킷"), _t("티셔츠"), _b("면바지"), _h("운동화")),
    _s("m-denimjacket-cotton", (12, 20), {"casual": (20, 30, 40)}, _o("데님 재킷"), _t("티셔츠"), _b("면바지"), _h("운동화")),
    _s("m-shirtknit-cotton", (17, 23), {"business_casual": ALL}, _t("니트"), _b("면바지"), _h("로퍼")),
    _s("m-suit", FORMAL, {"business_formal": ALL}, _o("정장 재킷"), _t("셔츠"), ("tie", "넥타이"), _b("정장 바지"), _h("구두")),
    _s("m-suit-open", (15, 18), {"business_formal": ALL}, _o("정장 재킷"), _t("셔츠"), ("tie", "넥타이"), _b("정장 바지"), _h("구두")),
    _s("m-blazer-chino", (12, 23), {"business_casual": ALL}, _o("블레이저"), _t("니트"), _b("면바지"), _h("로퍼")),
    _s("m-sweatshirt-denim", (16, 21), {"casual": (20, 30, 40)}, _t("맨투맨"), _b("청바지"), _h("운동화")),
    _s("m-shirt-cotton", (19, 23), {"casual": ALL}, _t("셔츠"), _b("면바지"), _h("로퍼")),
    _s("m-summersuit", (18, None), {"business_formal": ALL}, _o("정장 재킷"), _t("셔츠"), ("tie", "넥타이"), _b("정장 바지"), _h("구두")),
    # 남성 여름
    _s("m-polo-cotton", SUMMER, {"casual": ALL, "business_casual": ALL}, _t("폴로 셔츠"), _b("면바지"), _h("로퍼")),
    _s("m-polo-shorts", SUMMER, {"casual": ALL}, _t("폴로 셔츠"), _b("반바지"), _h("샌들"), wet_ok=False),
    _s("m-openshirt-shorts", SUMMER, {"casual": (20, 30, 40)}, _o("반팔 셔츠"), _t("티셔츠"), _b("반바지"), _h("운동화")),
    _s("m-ssshirt-slacks", SUMMER, {"business_casual": ALL}, _t("반팔 셔츠"), _b("슬랙스"), _h("로퍼")),
    _s("m-knitpolo-slacks", SUMMER, {"business_casual": ALL}, _t("반팔 니트 폴로"), _b("슬랙스"), _h("로퍼")),
    _s("m-tee-denim", SUMMER, {"casual": YOUNG}, _t("반팔 티셔츠"), _b("와이드 청바지"), _h("운동화")),
    _s("m-openshirt-cotton", SUMMER, {"casual": ALL}, _o("반팔 셔츠"), _t("티셔츠"), _b("면바지"), _h("로퍼")),
    # 여성 봄·가을
    _s("f-trench-denim", SPRING, {"casual": ALL, "business_casual": YOUNG}, _o("트렌치코트"), _t("니트"), _b("청바지"), _h("운동화")),
    _s("f-trench-slacks", SPRING, {"business_casual": ALL}, _o("트렌치코트"), _t("니트"), _b("슬랙스"), _h("로퍼")),
    _s("f-blazer-denim", (12, 23), {"casual": ALL, "business_casual": YOUNG}, _o("블레이저"), _t("티셔츠"), _b("청바지"), _h("로퍼")),
    _s("f-tweed-slacks", (12, 20), {"business_casual": (30, 40, 50)}, _o("트위드 재킷"), _t("니트"), _b("슬랙스"), _h("로퍼")),
    _s("f-cardigan-slacks", (15, 23), {"business_casual": ALL}, _o("카디건"), _t("블라우스"), _b("슬랙스"), _h("플랫슈즈")),
    _s("f-suit-knit", (15, 23), {"business_formal": ALL}, _o("정장 재킷"), _t("니트"), _b("정장 바지"), _h("구두"), ("bag", "가방")),
    # 겨울 묶음(5~12도)에 있던 두 벌. 코트 없이 입기엔 추워 15도부터로 옮겼다(12/30)
    _s("f-cardigan-skirt", (15, 20), {"business_casual": (30, 40, 50), "casual": (40, 50)}, _o("카디건"), _t("니트"), _b("미디 스커트"), _h("플랫슈즈")),
    _s("f-dress-jacket", (15, 20), {"business_formal": OLDER}, _o("블레이저"), _t("원피스"), _h("플랫슈즈"), ("bag", "가방"), wet_ok=False),
    _s("f-suit-skirt", WARM, {"business_formal": ALL}, _o("정장 재킷"), _t("블라우스"), _b("정장 치마"), _h("구두"), ("bag", "가방")),
    _s("f-shirt-denim", (19, 23), {"casual": ALL, "business_casual": YOUNG}, _t("셔츠"), _b("와이드 청바지"), _h("플랫슈즈")),
    _s("f-denimjacket-dress", (16, 23), {"casual": YOUNG}, _o("데님 재킷"), _t("원피스"), _h("운동화")),
    _s("f-blouse-skirt", (18, 23), {"business_casual": ALL}, _t("블라우스"), _b("미디 스커트"), _h("플랫슈즈")),
    _s("f-sweatshirt-cotton", (16, 21), {"casual": ALL}, _t("맨투맨"), _b("와이드 팬츠"), _h("운동화")),
    _s("f-suit-trench", FORMAL_COAT, {"business_formal": ALL}, ("over", "트렌치코트"), _o("정장 재킷"), _t("블라우스"), _b("정장 바지"), _h("구두"), ("bag", "가방")),
    _s("f-suit-skirt-trench", FORMAL_COAT, {"business_formal": ALL}, ("over", "트렌치코트"), _o("정장 재킷"), _t("블라우스"), _b("정장 치마"), _h("구두"), ("bag", "가방")),
    _s("f-cardigan-denim", (15, 21), {"casual": ALL, "business_casual": YOUNG}, _o("카디건"), _t("티셔츠"), _b("청바지"), _h("운동화")),
    _s("f-windbreaker-denim", (12, 20), {"casual": (20, 30)}, _o("바람막이"), _t("티셔츠"), _b("와이드 청바지"), _h("운동화")),
    _s("f-formaldress", (20, None), {"business_formal": ALL}, _t("원피스"), _h("구두"), ("bag", "가방")),
    # 여성 여름
    _s("f-tee-skirt", SUMMER, {"casual": ALL}, _t("반팔 티셔츠"), _b("롱스커트"), _h("샌들"), wet_ok=False),
    _s("f-ssshirt-slacks", SUMMER, {"business_casual": ALL}, _t("반팔 셔츠"), _b("슬랙스"), _h("로퍼")),
    _s("f-ssknit-slacks", SUMMER, {"business_casual": ALL}, _t("반팔 니트"), _b("슬랙스"), _h("플랫슈즈")),
    _s("f-tee-denim", SUMMER, {"casual": YOUNG}, _t("반팔 티셔츠"), _b("청바지"), _h("운동화")),
    _s("f-ssdress", SUMMER, {"casual": ALL, "business_casual": ALL}, _t("원피스"), _h("샌들"), wet_ok=False),
    _s("f-openshirt-shorts", SUMMER, {"casual": YOUNG}, _o("린넨 셔츠"), _t("티셔츠"), _b("반바지"), _h("샌들"), wet_ok=False),
    _s("f-ssblouse-skirt", SUMMER, {"business_casual": ALL}, _t("반팔 블라우스"), _b("미디 스커트"), _h("플랫슈즈")),
    _s("f-summerjacket-slacks", SUMMER, {"business_formal": ALL}, _o("여름 재킷"), _t("민소매 블라우스"), _b("슬랙스"), _h("구두"), ("bag", "가방")),
    _s("f-ssblouse-cotton", SUMMER, {"casual": OLDER}, _t("반팔 블라우스"), _b("와이드 팬츠"), _h("플랫슈즈")),
)
