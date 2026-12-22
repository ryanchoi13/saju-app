"""2026-12-22 메뉴 끼니 다시 정하기 (정오님 + 말랑이 검토, dalha-research outbox/2026-12-22-01·02·05).

정오님 지적: 아침에 크림 파스타 같은 게 나온다. 원인은 12/17 '아침 넓히기' 규칙(점심 메뉴에 거의 다 아침을 붙임).
486개를 분류별로 하나씩 보고 끼니를 정했다. 결과는 menu_meals_20261222.txt (이름|끼니, B아침 L점심 D저녁 S간식).
이 표가 끼니의 최종값이다: 예전 점심 전용·저녁 전용 목록(daily_menu_copy)도 이 표에서 다시 만든다.
- 빼는 메뉴 4개: 치킨수프·계란초밥·그린커리·계란빵 (모르는 메뉴·잘 안 먹는 메뉴는 뺀다)
- 이름 바꿈: 연근조림 정식 → 연근조림
- 죽은 모두 같은 끼니(아침·점심·저녁), 저녁에는 덜 나오게 한다(DINNER_LIGHT).
주요 방향: 파스타·리조또·피자·중식은 점심·저녁, 면은 쌀국수 3개·유부우동만 아침 포함, 볶음밥은 오므라이스만 아침,
해장국·국밥·찌개 대부분 아침 포함, 샐러드 아침·점심, 김밥류 아침·점심, 포케 아침 포함, 닭갈비 저녁.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

_CODE = {"B": "breakfast", "L": "lunch", "D": "dinner", "S": "snack"}
MEALS = {
    name: frozenset(_CODE[c] for c in code)
    for name, code in (line.split("|") for line in
                       (Path(__file__).with_name("menu_meals_20261222.txt").read_text(encoding="utf-8").split("\n")) if line)
}
DELETED = frozenset({"치킨수프", "계란초밥", "그린커리", "계란빵"})
RENAMED = {"연근조림 정식": "연근조림"}
DINNER_LIGHT = frozenset(n for n in MEALS if n.endswith("죽"))   # 저녁에는 덜 나오게
DINNER_LIGHT_PENALTY = 6

LUNCH_ONLY = frozenset(n for n, p in MEALS.items() if "lunch" in p and "dinner" not in p)
DINNER_ONLY = frozenset(n for n, p in MEALS.items() if "dinner" in p and "lunch" not in p)

# 이 표에서 새로 아침에 들어간 원래 점심·저녁 메뉴(포케·유부초밥·감자탕 등). 아침 간단식 칸에는 넣지 않는다.
BREAKFAST_ADDED: frozenset[str] = frozenset()


def apply_meal_review(pool):
    global BREAKFAST_ADDED
    out, added = [], set()
    for item in pool:
        if item.name in DELETED:
            continue
        if item.name in RENAMED:
            item = replace(item, name=RENAMED[item.name])
        if item.name not in MEALS:
            raise ValueError("Menu missing from 2026-12-22 meal table: " + item.name)
        new = MEALS[item.name]
        if "breakfast" in new and "breakfast" not in item.periods:
            added.add(item.name)
        out.append(replace(item, periods=new))
    names = {m.name for m in out}
    if names != set(MEALS):
        raise ValueError("Meal table and pool differ: " + ", ".join(sorted(set(MEALS) ^ names)))
    BREAKFAST_ADDED = frozenset(added)
    return tuple(out)
