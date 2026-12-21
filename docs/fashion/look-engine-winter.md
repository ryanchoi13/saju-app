# 새 코디 엔진 (겨울, 2026-12-20)

기본은 꺼져 있다. 켜도 기존 `fashion_v2` 값은 바뀌지 않고 `daily_fortune.codi_looks`가 하나 더 나간다. 값이 있으면 오늘 탭의 '오늘의 행운 색' 카드가 '오늘의 코디'로 바뀌고, 없으면 예전 그대로다(`index.html` renderCodi, `assets/dalha-looks/screen.js`).

- `DALHA_CODI_LOOKS=off`(기본) | `allowlist` | `all`, 계정 목록은 `DALHA_CODI_LOOKS_ACCOUNTS`
- `fashion_v2/look_catalog.py`: 나이·성별·차림별 한 벌 목록(30벌)과 온도 범위
- `fashion_v2/wear_colors.json`: 행운 색 → 실제 옷 색. 값이 없는 옷에는 그 색을 쓰지 않는다
- `fashion_v2/look_engine.py`: 색 자리 규칙, 날짜별 돌려 쓰기, 평일·공휴일
- `assets/dalha-looks/`: 고친 그림과 칸 지도, `renderer.js`
- `scripts/build_codi_looks.py`: 원본 그림에서 위 그림을 다시 만든다(원본은 그대로)

근거와 정오님 결정: 프로젝트 문서 `claude/decisions-2026-12-20-codi-visual-review.md`

## 아직 없는 것
- 봄·여름·가을 묶음(낮 최고 체감온도 12도 이상이면 값을 내지 않는다)
- `draft: true`인 옷 색 6개(화이트·블랙·코랄·연핑크·머스타드·테라코타)는 검토 전 초안이다
- 임시공휴일·선거일은 정해지면 `HOLIDAYS`에 더해야 한다

## 2026-12-21 보완 (0차)
- 8~12도 칸: 옛 가을 그림 8벌을 같은 배경·그림자로 옮겼다(블루종 4·블레이저 2·카디건 1·블루종+셔츠 1). 구두는 안쪽을 칠한 승인 그림(all-070·all-047·f-formal-b)에서 가져온다(`scripts/build_codi_looks.py`의 `+shoe=`).
- 50대 남성 캐주얼 퀼팅 재킷은 운동화 판(`m-quilted-denim-snk`)을 쓴다(정오님 기준 8).
- 칸마다 고를 수 있는 그림(체감 −5·2·7·10도 평균): 2.4장 → 2.6장, 1장뿐인 경우 14 → 2.
- 머플러(`scarf`)·캡(`cap`) 자리 규칙을 엔진에 넣었다. 둘째 색 자리이고, 50세 이상은 색 있는 행운 색이 머플러 먼저. 그림은 1차 6장이 들어오면 연결한다.
- 그림 일부만 다시 만들기: `python scripts/build_codi_looks.py <그림 id> ...`(looks.json의 다른 줄은 그대로).

