"""2026-12-17 메뉴 풀 확장 (294 → 486) + 아침 폭 넓히기.

정오님(12/17): 1~2달 써 보니 가짓수가 적고 거의 안 나오는 메뉴가 있다 → 약 두 배로.
- 새 메뉴 193개(처음 206개에서 정오님 그림 검토 뒤 낯선 13개 뺌 — 샥슈카·프리타타·로코모코·니수아즈·미네스트로네·치킨난반·비리야니·락사·팟카파오·카오만가이·스팸 무스비·팔라펠 피타·달걀죽): 한식·양식·일식·중식·동남아 등. 등급(1~5)은 기존 편집 등급과 같은 뜻이다(측정값 아님).
- 간식·음료 전용 14개는 화면(아침·점심·저녁)에 나올 자리가 없어 한 번도 안 나왔다 → 끼니로 옮긴다.
  스무디·두유는 아침, 떡·빵과 차는 아침, 핫도그·쑥떡은 아침·점심, 닭꼬치·메밀전병은 점심.
- 아침 제한 완화: 점심에 먹는 것 중 너무 무겁지 않은 것은 아침에도 낸다(고기·국밥·해장국 포함).
  튀김·구이·전골·회·중식 요리·아주 매운 것·저녁 전용은 아침에서 뺀다.

표 한 줄 = 이름|요리권|오행|본뜬 그룹|분류|끼니(B아침 L점심 D저녁)|등급|메모
오행·그룹은 기존 25개 그룹의 결(신선·면·따뜻함·매운 국물·구이·밥·뿌리채소·맑은 국물·바다·검은 음식 등)에 맞춘 편집 해석이다.
"""
from __future__ import annotations

from dataclasses import replace

_RAW = """
감자국|korean|土|earth_root|soup|BLD|3|아침 밥상형 국
아욱국|korean|木|wood_warm|soup|BLD|2|아침 밥상형 국
배추된장국|korean|土|earth_comfort|soup|BLD|3|아침 밥상형 국
시금치된장국|korean|木|wood_warm|soup|BLD|3|아침 밥상형 국
냉이된장국|korean|木|wood_fresh|soup|BLD|2|봄 한정
우거지된장국|korean|金|metal_clear_soup|soup|BLD|2|아침 밥상형 국
어묵국|korean|金|metal_clear_soup|soup|BLD|3|아침 밥상형 국
떡만둣국|korean|金|metal_clear_soup|soup|BLD|3|겨울에 강함
두부조림 정식|korean|土|earth_comfort|tofu_meal|BLD|3|아침 밥상형
조기구이|korean|水|water_fish_meal|fish_meal|BLD|2|아침 밥상형 생선
가자미구이|korean|水|water_fish_meal|fish_meal|BLD|2|아침 밥상형 생선
삼치구이|korean|水|water_fish_meal|fish_meal|LD|2|
고등어조림|korean|水|water_fish_meal|fish_meal|LD|3|
코다리조림|korean|水|water_fish_meal|fish_meal|LD|2|
갈치구이|korean|水|water_fish_meal|fish_meal|LD|2|
보리굴비 정식|korean|水|water_fish_meal|fish_meal|LD|1|
간장게장 정식|korean|水|water_fish_meal|seafood_meal|LD|2|
장어구이|korean|水|water_fish_meal|fish_meal|D|2|여름 보양
잣죽|korean|金|metal_breakfast|porridge|B|1|아침 밥상형 죽
참치야채죽|korean|水|water_black_food|porridge|BL|2|아침 밥상형 죽
갈비탕|korean|金|metal_clear_soup|soup|LD|4|
꼬리곰탕|korean|金|metal_clear_soup|gukbap|LD|2|
도가니탕|korean|金|metal_clear_soup|soup|LD|1|
소머리국밥|korean|金|metal_clear_soup|gukbap|LD|2|
추어탕|korean|土|earth_comfort|soup|LD|3|가을에 강함
선지해장국|korean|火|fire_spicy_soup|gukbap|LD|2|아침엔 무거워 점심·저녁만
꽃게탕|korean|水|water_sea_soup|soup|D|2|가을 제철
연포탕|korean|水|water_sea_soup|soup|D|1|
도다리쑥국|korean|水|water_sea_soup|soup|LD|1|봄 한정
동태찌개|korean|火|fire_spicy_soup|stew|LD|3|
참치김치찌개|korean|火|fire_spicy_soup|stew|LD|3|김치찌개와 한 묶음
차돌된장찌개|korean|土|earth_comfort|stew|LD|3|된장찌개와 한 묶음
짜글이|korean|火|fire_spicy_soup|stew|LD|2|
김치찜|korean|火|fire_spicy_soup|stew|LD|3|
닭볶음탕|korean|火|fire_spicy_soup|stew|D|4|
갈비찜|korean|土|earth_comfort|meat_grill|D|3|
안동찜닭|korean|土|earth_comfort|chicken|LD|4|
매운 등갈비찜|korean|火|fire_grill|meat_grill|D|2|
곱창전골|korean|火|fire_gentle_warmth|hotpot|D|2|
만두전골|korean|金|metal_clear_soup|hotpot|D|2|
불고기전골|korean|土|earth_comfort|hotpot|D|2|
밀푀유나베|korean|金|metal_clear_soup|hotpot|D|3|
낙지볶음|korean|火|fire_grill|seafood_meal|LD|3|
오삼불고기|korean|火|fire_grill|meat_stirfry|LD|3|
돼지불고기|korean|火|fire_grill|meat_stirfry|LD|3|
뚝배기불고기|korean|土|earth_comfort|meat_stirfry|LD|3|
콩나물불고기|korean|火|fire_grill|meat_stirfry|LD|2|
돼지갈비|korean|火|fire_grill|meat_grill|D|4|
LA갈비|korean|火|fire_grill|meat_grill|D|3|
스테이크|korean|金|metal_simple_protein|meat_grill|D|3|
족발|korean|金|metal_simple_protein|meat_grill|D|4|
오리주물럭|korean|火|fire_grill|meat_stirfry|D|2|
해물파전|korean|水|water_global|seafood_meal|LD|3|
김치전|korean|火|fire_red_meal|vegetable_meal|LD|3|
감자전|korean|土|earth_root|vegetable_meal|D|2|저녁 전용(정오님 12/21)
녹두빈대떡|korean|土|earth_root|vegetable_meal|LD|2|
비빔냉면|korean|木|wood_noodle|noodles|L|4|여름에 강함
회냉면|korean|水|water_cool_light|noodles|L|2|
밀면|korean|金|metal_crisp|noodles|L|2|여름에 강함
쫄면|korean|火|fire_red_meal|noodles|L|3|
열무국수|korean|木|wood_tangy|noodles|L|2|여름 한정
장칼국수|korean|火|fire_spicy_soup|noodles|L|2|
들깨칼국수|korean|土|earth_comfort|noodles|L|2|
칼제비|korean|土|earth_comfort|noodles|L|2|
김치수제비|korean|火|fire_spicy_soup|noodles|L|2|
라볶이|korean|火|fire_red_meal|snack|L|3|떡볶이와 한 묶음
물회|korean|水|water_cool_light|raw_fish|LD|2|여름 한정
참치김밥|korean|水|water_black_food|rice_meal|BL|4|김밥과 한 묶음
충무김밥|korean|水|water_black_food|rice_meal|L|2|
주먹밥|korean|土|earth_rice|rice_meal|BL|3|
제육덮밥|korean|火|fire_grill|rice_bowl|L|4|
오징어덮밥|korean|火|fire_grill|rice_bowl|L|3|
불고기덮밥|korean|土|earth_rice|rice_bowl|L|3|
참치마요덮밥|korean|水|water_fish_meal|rice_bowl|L|3|
스팸마요덮밥|korean|土|earth_rice|rice_bowl|L|3|
장조림 버터밥|korean|土|earth_rice|rice_meal|BL|2|
산채비빔밥|korean|木|wood_fresh|bibimbap|LD|3|
콩나물비빔밥|korean|金|metal_crisp|bibimbap|LD|2|
멍게비빔밥|korean|水|water_fish_meal|bibimbap|LD|1|봄 제철
제육쌈밥|korean|木|wood_fresh|rice_meal|LD|3|
우렁쌈밥|korean|木|wood_fresh|rice_meal|LD|2|
방어회|korean|水|water_global|raw_fish|D|2|겨울 한정
과메기|korean|水|water_global|raw_fish|D|1|겨울 한정
대하구이|korean|水|water_global|seafood_meal|D|2|가을 한정
전어구이|korean|水|water_fish_meal|fish_meal|D|1|가을 한정
군고구마와 우유|korean|土|earth_breakfast|breakfast_bowl|B|3|아침 간단식
삶은 달걀과 바나나|korean|金|metal_breakfast|egg_meal|B|3|아침 간단식
단팥빵과 우유|korean|土|earth_breakfast|bread|B|2|아침 간단식
시리얼과 우유|western|金|metal_breakfast|breakfast_bowl|B|4|아침 간단식
클럽샌드위치|western|金|metal_breakfast|sandwich|BL|3|
참치샌드위치|western|水|water_global|sandwich|BL|3|
에그 머핀|western|火|fire_snack|bread|B|3|아침 간단식
크로크무슈|western|金|metal_breakfast|sandwich|BL|2|
에그베네딕트|western|火|fire_snack|egg_meal|B|1|
아메리칸 브렉퍼스트|western|火|fire_snack|egg_meal|B|2|베이컨·달걀·토스트 한 접시
와플|western|土|earth_breakfast|bread|B|2|
크림치즈 베이글|western|金|metal_breakfast|bread|B|3|
연어 베이글|western|水|water_global|bread|BL|2|
땅콩버터 바나나 토스트|western|土|earth_breakfast|toast|B|2|
치즈오믈렛|western|金|metal_breakfast|egg_meal|B|2|
치킨 또띠아 랩|western|木|wood_breakfast|wrap|BL|2|
반미|southeast_asian|木|wood_breakfast|sandwich|BL|2|
클램차우더|western|水|water_sea_soup|western_soup|BL|1|
까르보나라|western|金|metal_clean_meal|pasta|LD|4|
미트소스 스파게티|western|火|fire_red_meal|pasta|LD|3|
투움바 파스타|western|火|fire_red_meal|pasta|LD|3|
아라비아따|western|火|fire_red_meal|pasta|LD|2|
명란 파스타|western|水|water_global|pasta|LD|2|
미트 라자냐|western|火|fire_red_meal|pasta|LD|2|
먹물 리조또|western|水|water_black_food|pasta|LD|1|
맥앤치즈|western|金|metal_clean_meal|pasta|L|2|
감바스 알 아히요|western|水|water_global|seafood_meal|D|3|
함박스테이크|western|土|earth_global|meat_grill|LD|4|
치킨스테이크|western|金|metal_simple_protein|meat_grill|LD|3|
바비큐 폭립|western|火|fire_grill|meat_grill|D|2|
피시앤칩스|western|水|water_global|cutlet|LD|2|
치킨텐더 샐러드|western|木|wood_fresh|salad|L|3|
콥샐러드|western|木|wood_fresh|salad|L|3|
리코타 샐러드|western|金|metal_crisp|salad|L|2|
불고기피자|western|火|fire_red_meal|pizza|LD|3|
마르게리타 피자|western|火|fire_red_meal|pizza|LD|3|
포테이토피자|western|土|earth_global|pizza|LD|3|
고르곤졸라 피자|western|金|metal_clean_meal|pizza|LD|2|
하이라이스|western|土|earth_global|curry|LD|2|
비프스튜|western|土|earth_root|western_soup|D|1|겨울 한정
규동|japanese|土|earth_rice|rice_bowl|LD|3|
가츠동|japanese|土|earth_global|rice_bowl|LD|3|
텐동|japanese|水|water_global|rice_bowl|LD|2|
카이센동|japanese|水|water_fish_meal|rice_bowl|LD|2|
스테이크 덮밥|japanese|火|fire_grill|rice_bowl|LD|3|
가라아게 정식|japanese|火|fire_grill|chicken|LD|2|
규카츠|japanese|金|metal_simple_protein|cutlet|LD|2|
튀김우동|japanese|水|water_global|noodles|L|3|
카레우동|japanese|土|earth_global|noodles|L|2|
야끼소바|japanese|火|fire_red_meal|noodles|L|2|
쇼유라멘|japanese|金|metal_clear_soup|noodles|L|2|
미소라멘|japanese|土|earth_comfort|noodles|L|2|
나가사키 짬뽕|japanese|金|metal_clean_meal|chinese_noodles|L|2|
탄탄멘|japanese|火|fire_spicy_soup|noodles|L|2|
마파두부밥|chinese|火|fire_red_meal|rice_bowl|LD|3|
짬뽕밥|chinese|火|fire_spicy_soup|chinese_noodles|LD|3|
잡탕밥|chinese|金|metal_clean_meal|rice_bowl|LD|2|
짜장덮밥|chinese|土|earth_global|rice_bowl|L|2|
간짜장|chinese|土|earth_global|chinese_noodles|L|3|
울면|chinese|金|metal_clean_meal|chinese_noodles|L|1|
꿔바로우|chinese|金|metal_clean_meal|chinese_dish|D|3|
유린기|chinese|金|metal_clean_meal|chinese_dish|D|2|
깐쇼새우|chinese|火|fire_red_meal|chinese_dish|D|2|
고추잡채와 꽃빵|chinese|火|fire_red_meal|chinese_dish|D|2|
양장피|chinese|木|wood_tangy|chinese_dish|D|1|
마라샹궈|chinese|火|fire_red_meal|chinese_dish|LD|3|
훠궈|chinese|火|fire_gentle_warmth|hotpot|D|2|
샤오롱바오|chinese|金|metal_clean_meal|other|L|2|
누룽지탕|chinese|金|metal_clean_meal|chinese_dish|D|1|
동파육|chinese|水|water_global|meat_grill|D|1|
나시고렝|southeast_asian|火|fire_red_meal|fried_rice|LD|2|
미고렝|southeast_asian|火|fire_red_meal|noodles|L|1|
그린커리|southeast_asian|木|wood_warm|curry|LD|1|
버터치킨 커리|indian|土|earth_global|curry|LD|2|난과 함께
부리또|mexican|火|fire_red_meal|wrap|L|2|
퀘사디아|mexican|火|fire_red_meal|wrap|L|2|
타코|mexican|火|fire_red_meal|wrap|LD|2|
부추전|korean|木|wood_tangy|vegetable_meal|LD|2|
취나물밥|korean|木|wood_fresh|rice_meal|LD|2|봄에 강함
비빔막국수|korean|木|wood_noodle|noodles|L|2|
퀴노아 샐러드|western|木|wood_fresh|salad|L|1|
브로콜리 수프|western|木|wood_breakfast|western_soup|BL|1|
녹두죽|korean|木|wood_breakfast|porridge|B|1|아침 밥상형 죽
골뱅이무침과 소면|korean|木|wood_tangy|seafood_meal|D|2|
닭가슴살 샌드위치|western|木|wood_breakfast|sandwich|BL|2|
미나리 삼겹살|korean|木|wood_fresh|meat_grill|D|2|봄 한정
탕평채|korean|木|wood_tangy|vegetable_meal|LD|1|
베리 그릭요거트|western|木|wood_breakfast|breakfast_bowl|B|2|아침 간단식
낫토밥|japanese|水|water_black_food|rice_meal|B|1|아침 간단식
황태죽|korean|金|metal_breakfast|porridge|B|1|아침 밥상형 죽
두부 스크램블|western|土|earth_breakfast|tofu_meal|B|1|아침 간단식
순대볶음|korean|火|fire_grill|meat_stirfry|D|2|
닭강정|korean|火|fire_grill|chicken|LD|3|
두루치기|korean|火|fire_grill|meat_stirfry|LD|3|
육전|korean|金|metal_simple_protein|meat_grill|D|1|
알밥|korean|水|water_fish_meal|rice_bowl|LD|2|
연어장 덮밥|korean|水|water_fish_meal|rice_bowl|LD|2|
육회|korean|金|metal_simple_protein|raw_fish|D|2|
햄치즈 크루아상|western|金|metal_breakfast|bread|B|2|아침 간단식
계란빵|korean|土|earth_breakfast|bread|B|2|아침 간단식
막창구이|korean|火|fire_grill|meat_grill|D|1|
토마토 수프|western|火|fire_snack|western_soup|BL|1|
차슈덮밥|japanese|土|earth_global|rice_bowl|L|1|
팟씨유|southeast_asian|土|earth_global|noodles|L|1|
황태구이 정식|korean|金|metal_simple_protein|fish_meal|LD|2|
버섯들깨탕|korean|土|earth_comfort|soup|LD|1|
치킨마요덮밥|korean|土|earth_global|rice_bowl|L|3|
바지락 술찜|korean|水|water_global|seafood_meal|D|1|
"""

EXPANSION = tuple(
    dict(zip(("name", "cuisine", "element", "group", "category", "meals", "grade", "note"), line.split("|")))
    for line in _RAW.strip().splitlines()
)
CATEGORIES = {row["name"]: row["category"] for row in EXPANSION}
_PERIOD = {"B": "breakfast", "L": "lunch", "D": "dinner"}
_NOTE_SEASONS = {
    "봄 한정": "spring", "여름 한정": "summer", "가을 한정": "autumn", "겨울 한정": "winter",
    "봄 제철": "winter spring", "가을 제철": "autumn",
}
LUNCH_ONLY = frozenset(r["name"] for r in EXPANSION if "L" in r["meals"] and "D" not in r["meals"])
DINNER_ONLY = frozenset(r["name"] for r in EXPANSION if "D" in r["meals"] and "L" not in r["meals"])

# 12/17 정오님: 기존 메뉴와 겹쳐 하나로 합친 것(옛 이름 → 남는 이름)
MERGED_EXISTING = {"그릴드 스테이크": "스테이크"}

# 간식·음료 전용 → 끼니 (화면에 간식 칸이 없어 한 번도 안 나왔다)
SNACK_TO_MEAL = {
    "그린 스무디": "breakfast", "사과 셀러리 주스": "breakfast", "흰콩두유": "breakfast",
    "블루베리 검은콩 스무디": "breakfast",
    "생강차와 구운 떡": "breakfast", "계피차와 호두빵": "breakfast", "홍차와 에그타르트": "breakfast",
    "배도라지차와 쌀과자": "breakfast", "유자차와 백설기": "breakfast", "과일화채": "breakfast",
    "쑥떡과 차": "breakfast lunch", "핫도그": "breakfast lunch",
    "닭꼬치": "lunch", "메밀전병": "lunch",
}

# 아침에서 빼는 '무거운' 것. 분류 단위 + 이름 단위. 저녁 전용은 점심이 없어 애초에 넓히지 않는다.
BREAKFAST_HEAVY_CATEGORIES = frozenset({
    "chicken", "pizza", "hotpot", "raw_fish", "sushi", "chinese_dish", "burger", "cutlet", "meat_grill",
})
BREAKFAST_HEAVY_WORDS = (
    "마라", "짬뽕", "매운", "고추장", "닭갈비", "볶음탕", "두루치기", "오삼", "짜글이",
    "떡볶이", "라볶이",              # 10/14 정오님: 떡볶이는 아침 제외
    "김치찌개",                     # 11/11 정오님: 아침부터 너무 헤비
    "부대찌개", "감자탕", "알탕",
    "찜닭", "갈비찜", "해물찜", "아귀찜", "조개찜", "김치찜", "등갈비찜",
    "오징어볶음", "주꾸미볶음", "낙지볶음", "순대볶음",
)


def breakfast_ok(name: str, category: str) -> bool:
    return category not in BREAKFAST_HEAVY_CATEGORIES and not any(w in name for w in BREAKFAST_HEAVY_WORDS)


# 아침 넓히기로 '아침에도 되는' 메뉴가 된 것(원래 점심·저녁 메뉴). apply_expansion 이 채운다.
# 12/17 정오님: 아침 칸에서 원래 아침 메뉴(달걀샌드위치 등)를 밀어내면 안 된다 → daily.py 가 이 목록으로 자리를 가린다.
BREAKFAST_WIDENED: frozenset[str] = frozenset()


def apply_expansion(pool, build_group, category_of):
    """새 메뉴를 더하고, 간식 전용을 끼니로 옮기고, 아침을 넓힌다."""
    template = {}
    for item in pool:
        template.setdefault(item.group, item)
    result = []
    for item in pool:
        if item.name in MERGED_EXISTING:
            continue
        if item.name in SNACK_TO_MEAL:
            item = replace(item, periods=frozenset(SNACK_TO_MEAL[item.name].split()))
        result.append(item)
    for row in EXPANSION:
        base = template[row["group"]]
        periods = " ".join(_PERIOD[c] for c in row["meals"])
        seasons = next((v for k, v in _NOTE_SEASONS.items() if row["note"].startswith(k)),
                       " ".join(sorted(base.seasons)))
        item = build_group(row["element"], row["group"], seasons, periods, " ".join(sorted(base.tags)), row["name"])[0]
        result.append(replace(item, periods=frozenset(periods.split()), popularity=int(row["grade"]),
                              cuisine=row["cuisine"], familiarity=3))
    global BREAKFAST_WIDENED
    newly = set()
    widened = []
    for item in result:
        if ("lunch" in item.periods and "breakfast" not in item.periods and item.name not in SNACK_TO_MEAL
                and breakfast_ok(item.name, category_of(item.name))):
            item = replace(item, periods=item.periods | {"breakfast"})
            newly.add(item.name)
        widened.append(item)
    names = [m.name for m in widened]
    for target in MERGED_EXISTING.values():
        if target not in names:
            raise ValueError("Missing merge destination: " + target)
    if len(names) != len(set(names)):
        raise ValueError("Duplicate menu after expansion")
    BREAKFAST_WIDENED = frozenset(newly)
    return tuple(widened)
