"""겨울 코디 묶음(나이·성별·차림별). 2026-12-20 정오님 그림 검토와 조사 표(dalha-research v3-1)를 따른다.

한 줄이 한 벌이다. 옷을 무작위로 섞지 않는다. 나이대가 다르면 나오는 옷이 달라진다.
온도는 낮 최고 체감온도 기준이고 기존 정책과 같다: 롱패딩 0도 미만, 패딩·무스탕 5도 미만, 울 코트 9도 미만, 퀼팅 5~11도.
"""
from __future__ import annotations

TPOS = ("casual", "business_casual", "business_formal")
# 캐주얼 숏패딩은 낮 체감 8도까지(12/29 정오님: 추운데 캐주얼은 패딩을 입어도 된다). 낮이 5~7도면 아침저녁은 영하에 가깝다
CASUAL_PUFFER = (None, 8)
LONG, PUFFER, COAT, QUILTED, JACKET = (None, 0), (None, 5), (None, 9), (5, 12), (5, 12)
LIGHT = (8, 12)   # 블루종·블레이저·카디건(12/21 0차: 9~12도에 퀼팅 재킷만 있던 칸을 채움)


def _look(drawing, temp, gender, uses, parts, wet_ok=True, months=None, check=False, trim=()):
    """months: 이 달에만 나온다(없으면 온도만 본다). check: 줄 색을 따로 칠하는 작은 체크 그림. trim: 앱이 색을 정해 주는 칸(면바지 벨트 belt, 플리스 가슴 주머니 pocket, 무늬 스카프 print)"""
    return dict(months=months, check=check, trim=trim, id=drawing, drawing=drawing, temp=temp, gender=gender, uses=uses, wet_ok=wet_ok,
                parts=[dict(slot=s, label=n, kind=k) for s, n, k in parts])


# uses: 차림 -> 나이대. parts: (칸, 화면에 쓰는 이름, 옷 색 표의 옷 종류)
# 코트 이름(12/31 정오님): 겨울용은 길이와 상관없이 "코트", 봄·가을용은 "트렌치코트"와 "싱글 코트" 두 가지
OUTFITS = (
    # 여성 캐주얼 — 20·30대는 청바지와 운동화, 40대부터는 코트·미들 패딩과 긴 바지
    _look("f-shearling-denim", PUFFER, "female", {"casual": (20, 30)},
          [("outer", "무스탕", "shearling"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_mid"), ("shoes", "운동화", "sneaker")], wet_ok=False),
    _look("f-shortpuffer-denim", CASUAL_PUFFER, "female", {"casual": (20, 30)},
          [("outer", "숏패딩", "puffer"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_mid"), ("shoes", "운동화", "sneaker")]),
    _look("f-shortpuffer-cotton", CASUAL_PUFFER, "female", {"casual": (20, 30, 40)},
          [("outer", "숏패딩", "puffer"), ("top", "니트", "knit"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("f-midpuffer-cotton", PUFFER, "female", {"casual": (40, 50)},
          [("outer", "미들 패딩", "puffer"), ("top", "니트", "knit"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("f-longpuffer-cotton", LONG, "female", {"casual": (20, 30, 40, 50)},
          [("outer", "롱패딩", "puffer"), ("top", "니트", "knit"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("f-coat-cotton", COAT, "female", {"casual": (20, 30, 40, 50)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    # 여성 오피스 캐주얼
    _look("f-quilted-slacks", QUILTED, "female", {"casual": (20, 30, 40, 50), "business_casual": (20, 30, 40, 50)},
          [("outer", "퀼팅 재킷", "quilted"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "앵클부츠", "leather")]),
    _look("f-coat-slacks", COAT, "female", {"business_casual": (20, 30, 40, 50)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")], wet_ok=False),
    _look("f-puffer-cardigan", PUFFER, "female", {"business_casual": (30, 40, 50), "casual": (50,)},
          [("over", "숏패딩", "puffer"), ("outer", "카디건", "cardigan"), ("top", "니트", "knit"), ("bottom", "바지", "slacks"), ("shoes", "앵클부츠", "leather")]),
    _look("f-coat-dress", COAT, "female", {"business_casual": (20, 30)},
          [("outer", "코트", "coat"), ("top", "니트 원피스", "dress"), ("shoes", "앵클부츠", "leather"), ("bag", "크로스백", "bag")]),
    # 여성 정장
    _look("f-suit-longcoat", COAT, "female", {"business_formal": (20, 30)},
          [("over", "코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "니트", "knit"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather"), ("bag", "가방", "bag")], wet_ok=False),
    _look("f-suit-coat-loafer", COAT, "female", {"business_formal": (20, 30, 40, 50)},
          [("over", "코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "블라우스", "blouse"), ("bottom", "정장 바지", "suit"), ("shoes", "로퍼", "leather"), ("bag", "가방", "bag")]),
    _look("f-suit-coat-pumps", COAT, "female", {"business_formal": (40, 50)},
          [("over", "코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "블라우스", "blouse"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather"), ("bag", "가방", "bag")], wet_ok=False),
    # 남성 캐주얼
    _look("m-shortpuffer-hood", CASUAL_PUFFER, "male", {"casual": (20, 30)},
          [("outer", "숏패딩", "puffer"), ("top", "후드티", "hood"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("m-longpuffer-hood", LONG, "male", {"casual": (20, 30)},
          [("outer", "롱패딩", "puffer"), ("top", "후드티", "hood"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("m-shearling-denim", PUFFER, "male", {"casual": (20, 30, 40)},
          [("outer", "무스탕", "shearling"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_mid"), ("shoes", "첼시부츠", "leather")], wet_ok=False),
    _look("m-puffer-cardigan-denim", CASUAL_PUFFER, "male", {"casual": (40, 50)},
          [("over", "숏패딩", "puffer"), ("outer", "카디건", "cardigan"), ("top", "셔츠", "shirt"), ("bottom", "청바지", "denim_mid"), ("shoes", "운동화", "sneaker")]),
    _look("m-puffer-cardigan-cotton", CASUAL_PUFFER, "male", {"casual": (40, 50)},
          [("over", "숏패딩", "puffer"), ("outer", "카디건", "cardigan"), ("top", "셔츠", "shirt"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("m-quilted-denim", QUILTED, "male", {"casual": (20, 30, 40)},
          [("outer", "퀼팅 재킷", "quilted"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_mid"), ("shoes", "첼시부츠", "leather")]),
    # 12/20 정오님 기준 8: 50대 남성 캐주얼에는 부츠를 쓰지 않는다 → 같은 그림의 운동화 판
    _look("m-quilted-denim-snk", QUILTED, "male", {"casual": (50,)},
          [("outer", "퀼팅 재킷", "quilted"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_mid"), ("shoes", "운동화", "sneaker")]),
    # 12/29 정오님: 면바지는 캐주얼에서 모든 나이가 입는다. 코트+면바지는 40대까지(50대는 뺀다)
    _look("m-quilted-cotton", QUILTED, "male", {"casual": (20, 30, 40, 50)},
          [("outer", "퀼팅 재킷", "quilted"), ("top", "니트", "knit"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("m-coat-denim", COAT, "male", {"casual": (30, 40, 50)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_raw"), ("shoes", "운동화", "sneaker")]),
    _look("m-coat-turtleneck", COAT, "male", {"casual": (20, 30, 40)},
          [("outer", "코트", "coat"), ("top", "터틀넥 니트", "turtleneck"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    # 남성 오피스 캐주얼
    _look("m-coat-halfzip", COAT, "male", {"business_casual": (20, 30)},
          [("outer", "코트", "coat"), ("top", "하프집업 니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")], wet_ok=False),
    _look("m-coat-slacks", COAT, "male", {"business_casual": (20, 30, 40, 50)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")]),
    _look("m-coat-blazer", COAT, "male", {"business_casual": (30, 40, 50)},
          [("over", "코트", "coat"), ("outer", "블레이저", "jacket"), ("top", "터틀넥 니트", "turtleneck"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")]),
    _look("m-coat-vest", COAT, "male", {"business_casual": (40, 50)},
          [("outer", "코트", "coat"), ("top", "니트 베스트", "vest"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")], wet_ok=False),
    _look("m-puffer-cardigan-slacks", PUFFER, "male", {"business_casual": (30, 40, 50)},
          [("over", "숏패딩", "puffer"), ("outer", "카디건", "cardigan"), ("top", "셔츠", "shirt"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")], wet_ok=False),
    # 남성 정장
    _look("m-suit-coat", COAT, "male", {"business_formal": (20, 30, 40, 50)},
          [("over", "코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "셔츠", "shirt"), ("tie", "넥타이", "tie"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather")]),
    # 12/29 정오님: 머플러를 한 판. 평소 차례에는 넣지 않고 추운 날 같은 옷 대신 쓴다(look_engine.SCARF_OF). 말지 않고 길게 늘어뜨린다
    _look("m-suit-coat-scarf", COAT, "male", {"business_formal": (20, 30, 40, 50)},
          [("over", "코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "셔츠", "shirt"), ("tie", "넥타이", "tie"), ("scarf", "머플러", "scarf"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather")]),
    _look("m-suit-coat-derby", COAT, "male", {"business_formal": (20, 30, 40, 50)},
          [("over", "코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "셔츠", "shirt"), ("tie", "넥타이", "tie"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather")]),
    _look("m-suit-coat-derby-scarf", COAT, "male", {"business_formal": (20, 30, 40, 50)},
          [("over", "코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "셔츠", "shirt"), ("tie", "넥타이", "tie"), ("scarf", "머플러", "scarf"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather")]),
    _look("m-suit-longpuffer", LONG, "male", {"business_formal": (20, 30, 40)},
          [("over", "롱패딩", "puffer"), ("outer", "정장 재킷", "suit"), ("top", "셔츠", "shirt"), ("tie", "넥타이", "tie"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather")]),

    # 0차(12/21): 옛 가을 그림을 옮겨 8~12도 칸을 채운다. 블루종은 옷 색 표의 짧은 겉옷(quilted) 칸을 쓴다.
    _look("m-blouson-knit", LIGHT, "male", {"casual": (20, 30, 40, 50)},
          [("outer", "블루종", "quilted"), ("top", "니트", "knit"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("m-blouson-hood", LIGHT, "male", {"casual": (20, 30)},
          [("outer", "블루종", "quilted"), ("top", "후드티", "hood"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("m-blazer-slacks", LIGHT, "male", {"business_casual": (20, 30, 40, 50)},
          [("outer", "블레이저", "jacket"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")]),
    _look("m-blouson-shirt-slacks", LIGHT, "male", {"business_casual": (20, 30)},
          [("outer", "블루종", "quilted"), ("top", "셔츠", "shirt"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")]),
    _look("f-blouson-knit", LIGHT, "female", {"casual": (20, 30, 40, 50)},
          [("outer", "블루종", "quilted"), ("top", "니트", "knit"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("f-blouson-denim", LIGHT, "female", {"casual": (20, 30)},
          [("outer", "블루종", "quilted"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_mid"), ("shoes", "운동화", "sneaker")]),
    _look("f-blazer-slacks", LIGHT, "female", {"business_casual": (20, 30, 40, 50)},
          [("outer", "블레이저", "jacket"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")]),
    # 1차(12/21): 새로 그린 6장. 와이드(M1, 20·30대) · 롱코트 · 머플러(40·50대, 색 자리 규칙은 look_engine 8) · 캡(20대)
    _look("m-shortpuffer-wide", CASUAL_PUFFER, "male", {"casual": (20, 30)},
          [("outer", "숏패딩", "puffer"), ("top", "후드티", "hood"), ("bottom", "와이드 팬츠", "cotton"), ("shoes", "운동화", "sneaker")]),
    _look("m-shortpuffer-cap", CASUAL_PUFFER, "male", {"casual": (20,)},
          [("cap", "캡", "cap"), ("outer", "숏패딩", "puffer"), ("top", "후드티", "hood"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")]),
    # 12/30 정오님: 통 넓은 바지 대신 다른 코트 차림과 같은 슬랙스로(그림 이름은 그대로 둔다)
    _look("m-coat-wideslacks", COAT, "male", {"business_casual": (20, 30)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "더비 구두", "leather")]),
    _look("m-longcoat-slacks", COAT, "male", {"business_casual": (30, 40, 50)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "더비 구두", "leather")]),
    _look("m-coat-muffler", COAT, "male", {"business_casual": (40, 50)},
          [("scarf", "머플러", "scarf"), ("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")]),
    _look("f-coat-muffler", COAT, "female", {"casual": (40, 50), "business_casual": (40, 50)},
          [("scarf", "머플러", "scarf"), ("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")]),
    # 2차(12/23 정오님 "필요한 만큼 다 그리자"): 남성 가방 · 여성 스카프 · 와이드 · 롱스커트+롱부츠 · 플리스
    _look("m-coat-tote", COAT, "male", {"business_casual": (20, 30, 40, 50)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather"), ("bag", "토트백", "leather")]),
    _look("f-blazer-scarf", LIGHT, "female", {"business_casual": (40, 50)},
          [("scarf", "스카프", "scarf"), ("outer", "블레이저", "jacket"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")], trim=("print",)),
    _look("f-coat-wideslacks", COAT, "female", {"business_casual": (20, 30)},
          [("outer", "코트", "coat"), ("top", "터틀넥 니트", "turtleneck"), ("bottom", "와이드 슬랙스", "slacks"), ("shoes", "로퍼", "leather")], wet_ok=False),
    _look("f-coat-longskirt", COAT, "female", {"business_casual": (20, 30, 40, 50), "casual": (40, 50)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "롱스커트", "slacks"), ("shoes", "롱부츠", "leather")], wet_ok=False),
    # 플리스는 체감 7~11도, 비·눈 제외(10/19 확정)
    _look("m-fleece-cotton", (7, 11), "male", {"casual": (20, 30, 40, 50)},
          [("outer", "플리스", "fleece"), ("top", "셔츠", "shirt"), ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")], wet_ok=False, trim=("belt", "pocket")),
    _look("f-fleece-denim", (7, 11), "female", {"casual": (20, 30, 40, 50)},
          [("outer", "플리스", "fleece"), ("top", "티셔츠", "knit"), ("bottom", "청바지", "denim_mid"), ("shoes", "운동화", "sneaker")], wet_ok=False, trim=("pocket",)),
    # 12/24 정오님: 남성 오피스 캐주얼이 정장과 너무 비슷하다 → 체크 재킷, 로퍼, 가죽 스니커즈.
    # 청바지와 블루종은 20·30대만, 40대부터는 재킷(체크 재킷 포함)
    _look("m-checkblazer-slacks", LIGHT, "male", {"business_casual": (30, 40, 50)},
          [("outer", "체크 재킷", "check"), ("top", "니트", "knit"), ("bottom", "슬랙스", "slacks"), ("shoes", "로퍼", "leather")],
          months=(12, 1, 2), check=True),   # 12/30 정오님: 겨울에만, 겉에 코트를 안 입으니 살짝 추운 날(8~11도)
    # 코트 안에 체크 재킷을 입던 차림은 뺐다(12/30 정오님: 체크 재킷 위에는 코트를 안 입는다)
    _look("m-blazer-denim", LIGHT, "male", {"business_casual": (20, 30)},
          [("outer", "블레이저", "jacket"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_raw"), ("shoes", "로퍼", "leather")]),
    _look("m-coat-denim-loafer", COAT, "male", {"business_casual": (20, 30)},
          [("outer", "코트", "coat"), ("top", "니트", "knit"), ("bottom", "청바지", "denim_raw"), ("shoes", "로퍼", "leather")]),
    _look("m-blazer-cotton-lsnk", LIGHT, "male", {"business_casual": (20, 30, 40, 50)},
          [("outer", "블레이저", "jacket"), ("top", "니트", "knit"), ("bottom", "면바지", "chino_w"), ("shoes", "가죽 스니커즈", "leather_sneaker")]),
    _look("m-coat-cotton-lsnk", COAT, "male", {"business_casual": (20, 30, 40, 50)},
          [("outer", "코트", "coat"), ("top", "터틀넥 니트", "turtleneck"), ("bottom", "면바지", "chino_w"), ("shoes", "가죽 스니커즈", "leather_sneaker")]),
    _look("m-puffer-cardigan-lsnk", PUFFER, "male", {"business_casual": (20, 30)},
          [("over", "숏패딩", "puffer"), ("outer", "카디건", "cardigan"), ("top", "셔츠", "shirt"), ("bottom", "면바지", "chino_w"), ("shoes", "가죽 스니커즈", "leather_sneaker")]),
    # 8~12도 정장은 늘 트렌치(12/30 정오님: 추운 날 정장에 외투가 빠지면 이상하다). 정장만 입는 차림은 15도부터 season_catalog 에서
    _look("m-suit-trench", LIGHT, "male", {"business_formal": (20, 30, 40, 50)},
          [("over", "트렌치코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "셔츠", "shirt"), ("tie", "넥타이", "tie"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather")]),
    # 12/30 정오님·말랑이: 외투 정장이 한 벌뿐이라 더했다. 50세 미만은 어깨 좁은 단추 3개, 50세부터는 품 넉넉한 단추 4개
    _look("m-suit-maccoat", LIGHT, "male", {"business_formal": (20, 30, 40)},
          [("over", "싱글 코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "셔츠", "shirt"), ("tie", "넥타이", "tie"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather")]),
    _look("m-suit-maccoat-box", LIGHT, "male", {"business_formal": (50,)},
          [("over", "싱글 코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "셔츠", "shirt"), ("tie", "넥타이", "tie"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather")]),
    _look("f-suit-skirt-trench", LIGHT, "female", {"business_formal": (20, 30, 40, 50)},
          [("over", "트렌치코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "블라우스", "blouse"), ("bottom", "정장 치마", "suit"), ("shoes", "구두", "leather"), ("bag", "가방", "bag")]),
    _look("f-suit-trench", LIGHT, "female", {"business_formal": (20, 30, 40, 50)},
          [("over", "트렌치코트", "coat"), ("outer", "정장 재킷", "suit"), ("top", "블라우스", "blouse"), ("bottom", "정장 바지", "suit"), ("shoes", "구두", "leather"), ("bag", "가방", "bag")]),
)


def age_band(age: int | None) -> int:
    if age is None:
        return 30
    return 20 if age < 30 else 30 if age < 40 else 40 if age < 50 else 50


def outfits_for(gender: str, tpo: str, age: int | None) -> list[dict]:
    band = age_band(age)
    return [o for o in OUTFITS if o["gender"] == gender and band in o["uses"].get(tpo, ())]
