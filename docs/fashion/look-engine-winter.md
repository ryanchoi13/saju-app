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
- 9~12도에 입을 겉옷이 퀼팅 재킷 하나뿐이라 같은 옷이 이어질 수 있다
- `draft: true`인 옷 색 6개(화이트·블랙·코랄·연핑크·머스타드·테라코타)는 검토 전 초안이다
- 임시공휴일·선거일은 정해지면 `HOLIDAYS`에 더해야 한다
