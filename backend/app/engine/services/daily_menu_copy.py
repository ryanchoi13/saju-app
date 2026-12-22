"""Tab 1 홈 '오늘 뭐 먹지?' 카드의 끼니 데이터와 화면 문구.

2026-10-14 정오님: 외식·집밥·다이어트 구분을 없애고 아침·점심·저녁을 보여 준다.
끼니마다 두 개("이거나 이거"), 하루에 한 번 정해져 언제 다시 봐도 같다.
- 메뉴 선택 계산은 daily.py(_menu_curation)와 daily_menu.py 가 한다. 이 파일은 화면에 나가는 말만 가진다.
- 집필 헌칙: 의학 경고·질병 예방·효능 표현 금지, HR 금기어 금지. 오행은 '그날의 결에 어울리는 취향 제안'이라는
  상징 언어로만 쓴다. (칼로리 숫자는 화면에 싣지 않는다 — 내부 추정치다.)
"""
from __future__ import annotations

from app.engine.services.daily_copy import ELEMENT_KO, find_flagged, _pick  # noqa: F401

COPY_VERSION = "dalha-daily-menu-3"

# (끼니 키, 화면 이름, 고를 때 쓰는 기준 시각)
MEALS = (
    ("breakfast", "아침", 8),
    ("lunch", "점심", 12),
    ("dinner", "저녁", 19),
)
MEAL_KEYS = tuple(k for k, _, _ in MEALS)

# 점심·저녁 나누기 (2026-10-14 정오님이 편집표에서 메뉴마다 정함). 여기 없는 점심·저녁 메뉴는 둘 다 어울린다.
# 점심 카드는 DINNER_ONLY 를, 저녁 카드는 LUNCH_ONLY 를 뺀다.
LUNCH_ONLY = frozenset({
    "BLT 샌드위치", "감자샐러드 샌드위치", "감자수제비", "감자수프", "감자옹심이", "검은콩국수", "그릭샐러드", "김치말이국수", "나박김치국수",
    "냉모밀", "냉우동", "단호박샌드위치", "달걀샌드위치", "닭가슴살 그린샐러드", "닭가슴살 포케", "닭고기쌀국수", "닭죽", "루꼴라 샌드위치",
    "매운 소고기 쌀국수", "메밀 비빔국수", "메밀국수", "물냉면", "바지락칼국수", "바질 토마토 파니니", "백김치국수", "백짬뽕", "볶음짬뽕", "분짜",
    "비빔국수", "새우팟타이", "서리태콩국수", "소고기 포케", "소고기죽", "시저샐러드", "아보카도 샐러드", "야채수프", "야채죽", "양송이스프",
    "양지 소고기 쌀국수", "양파수프", "연두부 채소샐러드", "연어 포케", "오리훈제샐러드", "온메밀소바", "우육면", "유부우동", "잔치국수", "전복죽",
    "짜장라면", "짜장면", "초계국수", "치킨수프", "카프레제 샐러드", "팥죽", "해물볶음우동", "해물짬뽕", "해물칼국수", "햄에그 샌드위치",
    "햄치즈 샌드위치",
})
DINNER_ONLY = frozenset({
    "간장치킨", "고추장삼겹살", "깐풍기", "닭갈비", "돼지고기수육", "문어숙회", "버섯전골", "보쌈 정식", "삼겹살구이",
    "새우소금구이", "생선회", "소고기 샤브샤브", "소고기편채", "스키야키", "양념치킨", "오뎅나베", "오븐구이 치킨", "오징어볶음", "조개구이",
    "조개찜", "주꾸미볶음", "참치회", "채소 듬뿍 아귀찜", "탄두리치킨", "탕수육", "편백찜", "해물찜", "해파리냉채", "후라이드치킨",
})

# 12/17 메뉴 확장분의 점심·저녁 전용
from app.engine.services.menu_catalog_expansion import LUNCH_ONLY as _NEW_LUNCH, DINNER_ONLY as _NEW_DINNER  # noqa: E402
LUNCH_ONLY = LUNCH_ONLY | _NEW_LUNCH
DINNER_ONLY = DINNER_ONLY | _NEW_DINNER
# 12/22 정오님: 끼니를 메뉴마다 다시 정한 표가 최종값. 위 목록 대신 그 표에서 만든다.
from app.engine.services.menu_meal_review import LUNCH_ONLY, DINNER_ONLY  # noqa: E402,F811

# 2026-11-04 정오님: "수 기운을 채워 보는 날, 촉촉하고 깊은 맛이 스며드는 한 끼" 같은 맛 묘사는 실제 메뉴와 안 맞고
# (오코노미야키·김밥) 굳이 오행 이름을 말할 필요도 없다 → 오행과 상관없이 한 문장. 오행은 메뉴 고르기에만 쓴다.
HEADLINE = "오늘의 기운에 맞는 한 끼를 골랐어요."
CAPTION = "둘 중 마음 가는 쪽으로 골라 보세요."
EMPTY_TEXT = "이 끼니에 어울리는 메뉴를 찾지 못했어요. 다른 끼니를 눌러 보세요."
FOOTNOTE = "메뉴는 계절에 맞춘 취향 제안이에요. 하루 동안 그대로예요."


def compose_meal_card(meal: str, element: str, menus: list[str], seed: int) -> dict:
    meal = meal if meal in MEAL_KEYS else "lunch"
    key = element if element in ELEMENT_KO else "土"
    label = next(name for k, name, _ in MEALS if k == meal)
    return dict(
        mode=meal, label=label, sub_label="", element=key, element_ko=ELEMENT_KO[key],
        headline=HEADLINE, caption=CAPTION,
        menus=list(menus), available=bool(menus), empty_text="" if menus else EMPTY_TEXT,
    )
