"""사례 카드 다시 세기 — 포인트 색은 어디에 오는가 (2026-11-25).

docs/codi-knowledge/cases/<나라>-<집단>-<스타일>-<시즌>.md 의 카드 표(룩북·실착)를 읽어,
착장마다 '색 있는 색'(무채·가라앉은 색이 아닌 색)이 어느 자리에 있는지 센다.
정오님 질문(2026-11-24 시안): 행운 색이 가방·신발로 자주 가는데 실제 착장도 그런가.

- 자리: 아우터 / 상의 / 이너(상의 칸의 '+' 뒤) / 하의 / 다리(타이츠·양말) / 신발 / 가방 / 모자 / 머플러·스카프 / 벨트
- 색: 글자에서 색 낱말을 찾는다(화면 근사값 기록이라 근사). 공식집 2절 기준으로
  무채·가라앉은 색(블랙·흰·회색·네이비·베이지·브라운·카키·올리브·데님 등)은 '바탕', 나머지는 '색 있음'.
  올리브·카키는 공식집에서 가라앉은 색이라 바탕으로 센다.
- 장신구(시계·목걸이·선글라스 등)와 무늬 설명만 있는 칸은 세지 않는다.
- 결과: python3 scripts/codi_point_color_stats.py  → 표를 출력하고 /tmp/codi_point_stats.json 저장
- 시험용 빼고 세기: python3 scripts/codi_point_color_stats.py --exclude-test
- 연령 미표기 집단(2026-12-10 PR #437 리뷰): 2차 파일 첫 줄 집단을 f-na / m-na(성별만 확인)로 적으면
  '20대 여성'·'40대 남성' 누적 줄에 넣지 않고, 칸별·상황별 줄에만 따로 나온다.
- 혼합 연령 집단(2026-12-19 PR #493 리뷰): 대상이 20대와 30대에 걸친 브랜드(2535·2030 등)는 f20-30 / m20-30으로 적는다.
  누적 줄에는 넣지 않고 칸별 줄에만 나온다.
  (README "시험용 떼어 두기": 5의 배수 카드는 공식 근거 수에서 뺀다. 2026-12-08 PR #431 리뷰로 추가.
   옵션 없이 돌리면 예전과 같이 시험용을 포함해 센다 — 앞 기록과 비교할 때 쓴다.)
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "docs" / "codi-knowledge" / "cases"

# 색 낱말 → (분류, 대표 이름). 긴 낱말을 먼저 찾는다.
CHROMA = {
    "버건디": "버건디", "와인": "버건디", "레드": "빨강", "빨강": "빨강", "빨간": "빨강", "체리": "빨강",
    "핑크": "핑크", "분홍": "핑크", "로즈": "핑크", "코랄": "코랄", "살구": "코랄", "피치": "코랄",
    "오렌지": "주황", "주황": "주황", "러스트": "러스트", "테라코타": "러스트", "적갈": "러스트", "벽돌": "러스트",
    "머스타드": "노랑", "머스터드": "노랑", "옐로": "노랑", "노랑": "노랑", "노란": "노랑", "연노랑": "노랑", "버터": "노랑", "레몬": "노랑",
    "그린": "초록", "초록": "초록", "녹색": "초록", "포레스트": "초록", "세이지": "초록", "민트": "초록", "에메랄드": "초록", "연두": "초록",
    "블루": "파랑", "파랑": "파랑", "파란": "파랑", "코발트": "파랑", "하늘": "파랑", "스카이": "파랑", "라이트블루": "파랑", "로열": "파랑",
    "퍼플": "보라", "보라": "보라", "라벤더": "보라", "플럼": "보라", "자주": "보라", "바이올렛": "보라",
    "청록": "청록", "틸": "청록", "터콰이즈": "청록",
}
NEUTRAL = ["블랙", "검정", "검은", "화이트", "흰", "아이보리", "크림", "오프화이트", "에크루", "회색", "그레이", "멜란지", "차콜",
           "네이비", "남색", "베이지", "샌드", "카멜", "탄", "토프", "오트밀", "브라운", "갈색", "초콜릿", "카키", "올리브",
           "데님", "인디고", "중청", "연청", "진청", "흑청", "생지", "실버", "은색", "골드", "금색", "누드", "스톤", "그레이지"]
# 다크 네이비·라이트 그레이 등은 NEUTRAL 낱말로 잡힌다. '하늘'이 '하늘색' 등으로 쓰인다.
SKIP_SEG = ("시계", "목걸이", "귀걸이", "팔찌", "반지", "선글라스", "안경", "이어폰", "헤어", "폰", "우산")
BAG = ("가방", "백", "토트", "숄더", "크로스", "클러치", "파우치", "에코", "버킷백", "호보")
HAT = ("모자", "캡", "비니", "버킷", "베레", "헌팅", "바라클라바", "이어머프", "귀마개")
SCARF = ("머플러", "스카프", "목도리", "스톨", "숄")
LEGS = ("타이츠", "양말", "삭스", "레그워머", "니삭스", "스타킹")
BELT = ("벨트",)

WORDS = sorted(list(CHROMA) + NEUTRAL, key=len, reverse=True)
# 색 낱말이 들어 있지만 색이 아닌 낱말: '스틸'(스틸 그레이·스틸레토)·'유틸리티'의 '틸'을 청록으로 세지 않는다(2026-12-16 고침).
NOT_COLOR = ("스틸", "유틸리티")


def colors_in(text):
    """글자에서 색 낱말을 찾아 [(분류, 이름)]. 괄호 안을 먼저 본다."""
    inside = " ".join(re.findall(r"\(([^)]*)\)", text)) or text
    found, used = [], [False] * len(inside)
    for w in NOT_COLOR:
        for m in re.finditer(re.escape(w), inside):
            for i in range(m.start(), m.end()):
                used[i] = True
    for w in WORDS:
        for m in re.finditer(re.escape(w), inside):
            if any(used[m.start():m.end()]):
                continue
            for i in range(m.start(), m.end()):
                used[i] = True
            found.append((m.start(), ("chroma", CHROMA[w]) if w in CHROMA else ("neutral", w)))
    return [c for _, c in sorted(found)]


def split_segments(text):
    # "안 보임(블랙 끝만)"처럼 괄호 설명이 붙은 '안 보임'도 보이지 않는 것으로 뺀다(2026-12-18 PR #486 리뷰).
    # 기준: 카드에 '안 보임'으로 적은 자리는 괄호 안에 일부 색을 적었어도 '보이는 신발·가방' 수에 넣지 않는다.
    # 다만 괄호 안에 양말·타이츠처럼 다른 자리가 보인다고 적었으면 그 자리(다리)로는 센다
    # (예: kr-m40-classic-fw #3 신발 칸 "안 보임(짙은 녹색 양말이 보임)").
    def keep(seg):
        if not seg or seg in ("—", "-", "없음", "안 보임"):
            return False
        return not seg.startswith("안 보임") or any(k in seg for k in LEGS)
    return [s.strip() for s in re.split(r"\s\+\s|,\s(?![^()]*\))", text) if keep(s.strip())]


def slot_of(seg, column):
    if any(k in seg for k in SKIP_SEG):
        return None
    if any(k in seg for k in LEGS):
        return "다리"
    # '숄더백'·'오프숄더'의 '숄'을 머플러(숄)로 세지 않는다(2026-11-26 고침).
    # '숄칼라'(코트·카디건 깃 모양)의 '숄'도 머플러로 세지 않는다(2026-12-18 고침).
    if any(k in seg.replace("숄더", "").replace("숄칼라", "") for k in SCARF):
        return "머플러·스카프"
    # '버킷백'·'버킷 숄더백'의 '버킷'을 모자(버킷햇)로 세지 않는다(2026-12-15 고침).
    if column == "가방·소품" and "버킷" in seg and any(k in seg for k in ("백", "가방", "숄더", "토트")):
        return "가방"
    if any(k in seg for k in HAT):
        return "모자"
    if any(k in seg for k in BELT):
        return "벨트"
    if column == "가방·소품":
        return "가방" if any(k in seg for k in BAG) else None
    return column


def parse_file(path):
    m = re.match(r"(kr|us|eu|jp)-(f20|m40)-([a-z-]+)-(fw|ss)\.md", path.name)
    if m:
        country, group, style, season = m.groups()
    else:
        # 2차 조사 파일(r2-<번호>-<이름>.md)은 첫 줄 <!-- stats: <나라> <집단> <시즌> --> 으로 읽는다(2026-11-25).
        # 3차 조사 파일(r3-<번호>-<이름>.md)도 같은 방식으로 읽는다. 3차에서 연 40대 여성 집단 f40을 더함(2026-12-17).
        m2 = re.match(r"(r[2345])-(\d+)-[a-z0-9-]+\.md", path.name)  # r4 = 4차 나이 차이 조사(12/18), r5 = 5차(12/31)
        meta = re.search(r"<!--\s*stats:\s*(kr|us|eu|jp)\s+(f20-30|m20-30|f20|f30|f40|f50|m20|m30|m40|m50|f-na|m-na)\s+(fw|ss)\s*-->", path.read_text(encoding="utf-8")) if m2 else None
        if not meta:
            return []
        country, group, season = meta.groups()
        style = m2.group(1) + "-" + m2.group(2)
    rows, header, kind = [], None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            header = None if not line.strip() else header
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == "#":
            header = cells
            kind = "실착" if ("스냅 번호" in cells or "판정(크부장)" in cells) else "룩북"
            continue
        if not header or set(cells[0]) <= {"-", " "} or not cells[0].isdigit() or len(cells) != len(header):
            continue
        rec = dict(zip(header, cells))
        slots = []
        for col in ("아우터", "상의·이너", "하의", "신발", "가방·소품"):
            text = rec.get(col, "")
            for i, seg in enumerate(split_segments(text)):
                base = col
                if col == "상의·이너":
                    base = "상의" if i == 0 else "이너"
                s = slot_of(seg, base)
                if not s:
                    continue
                for cls, name in colors_in(seg):
                    slots.append((s, cls, name))
        situation = rec.get("상황·계절", "")
        rows.append(dict(file=path.name, country=country, group=group, style=style, season=season, kind=kind,
                         situation=situation, test=bool(rec.get("시험용")), slots=slots))
    return rows


def summarize(rows, label):
    n = len(rows)
    if not n:
        return None
    chroma_slots = Counter()
    per_outfit = Counter()
    shoe = Counter()
    bag = Counter()
    chroma_names = Counter()
    for r in rows:
        cs = {(s, name) for s, cls, name in r["slots"] if cls == "chroma"}
        per_outfit[min(len({s for s, _ in cs}), 3)] += 1
        for s in {s for s, _ in cs}:
            chroma_slots[s] += 1
        for s, name in cs:
            chroma_names[name] += 1
        sh = [(cls, name) for s, cls, name in r["slots"] if s == "신발"]
        bg = [(cls, name) for s, cls, name in r["slots"] if s == "가방"]
        if sh:
            shoe["색 있음" if any(c == "chroma" for c, _ in sh) else "바탕색"] += 1
        if bg:
            bag["색 있음" if any(c == "chroma" for c, _ in bg) else "바탕색"] += 1
    return dict(label=label, n=n, with_color=n - per_outfit[0], per_outfit=dict(per_outfit),
                slots=dict(chroma_slots.most_common()), names=dict(chroma_names.most_common()),
                shoe=dict(shoe), bag=dict(bag))


def pct(a, b):
    return f"{a}/{b} ({round(100 * a / b)}%)" if b else "-"


def main():
    rows = [r for p in sorted(CASES.glob("*.md")) for r in parse_file(p)]
    if "--exclude-test" in sys.argv[1:]:
        rows = [r for r in rows if not r["test"]]
        print("(시험용 카드 뺌 — 근거 수 기준)")
    out = {"rows": len(rows), "groups": []}
    combos = []
    names = {"f20": "20대 여성", "m40": "40대 남성", "f40": "40대 여성",  # 12/18: 8집단(공식집 1-1절)
             "f30": "30대 여성", "f50": "50대 이상 여성", "m20": "20대 남성", "m30": "30대 남성", "m50": "50대 이상 남성"}
    for group in ("f20", "m40", "f40", "f30", "f50", "m20", "m30", "m50"):
        for kind in ("룩북", "실착"):
            for season in ("fw", "ss"):
                sel = [r for r in rows if r["group"] == group and r["kind"] == kind and r["season"] == season and r["country"] == "kr"]
                combos.append((f"한국 {names[group]} · {season.upper()} · {kind}", sel))
        sel = [r for r in rows if r["group"] == group and r["country"] in ("us", "eu")]
        combos.append((f"미국·유럽 {names[group]} · FW · 룩북", sel))
    for label, sel in combos:
        s = summarize(sel, label)
        if not s:
            continue
        out["groups"].append(s)
        print(f"\n## {label} — {s['n']}착장")
        print(f"- 색 있는 자리가 하나 이상: {pct(s['with_color'], s['n'])}  · 자리 수 분포 {s['per_outfit']}")
        print("- 색이 온 자리(착장 수): " + ", ".join(f"{k} {v}" for k, v in s["slots"].items()))
        print("- 색 이름: " + ", ".join(f"{k} {v}" for k, v in list(s["names"].items())[:10]))
        print(f"- 신발: {s['shoe']} · 가방: {s['bag']}")
    # 스타일별(한국, 룩북+실착)
    by_style = defaultdict(list)
    for r in rows:
        if r["country"] == "kr":
            by_style[(r["group"], r["style"], r["season"])].append(r)
    out["styles"] = {}
    print("\n## 한국 칸별 — 색 있는 착장 비율 · 가장 많이 온 자리")
    for key in sorted(by_style):
        s = summarize(by_style[key], "-".join(key))
        out["styles"]["-".join(key)] = s
        top = ", ".join(f"{k} {v}" for k, v in list(s["slots"].items())[:3])
        print(f"- {'-'.join(key)}: {pct(s['with_color'], s['n'])} · {top} · 신발 {s['shoe']} · 가방 {s['bag']}")
    # 상황별(룩북 상황 칸이 있는 것만)
    out["situations"] = {}
    print("\n## 한국 룩북 상황별")
    for group in ("f20", "m40", "f40", "f30", "f50", "m20", "m30", "m50"):
        for tag in ("출근", "주말", "데이트", "여행", "하객"):
            sel = [r for r in rows if r["country"] == "kr" and r["group"] == group and r["kind"] == "룩북" and tag in r["situation"]]
            s = summarize(sel, f"{group}-{tag}")
            if s:
                out["situations"][f"{group}-{tag}"] = s
                top = ", ".join(f"{k} {v}" for k, v in list(s["slots"].items())[:4])
                print(f"- {group} {tag}: {s['n']}착장 · 색 있음 {pct(s['with_color'], s['n'])} · {top}")
    # 상황별(실착, 상황 칸이 있는 것 — 2차 조사부터)
    # 2026-12-09: 2차 9번(SS 출근)부터 시즌을 나눠 센다. FW 줄의 이름·숫자는 예전과 같다(SS 줄만 새로 붙음).
    print("\n## 한국 실착 상황별(2·3차 조사 파일 r2-*·r3-*만 — 1차 카드의 상황 칸은 섞지 않음)")
    for season in ("fw", "ss"):
        for group in ("f20", "m40", "f40", "f30", "f50", "m20", "m30", "m50", "f-na", "m-na"):
            for tag in ("출근", "주말", "데이트", "나들이"):
                sel = [r for r in rows if r["country"] == "kr" and r["group"] == group and r["kind"] == "실착" and r["season"] == season
                       and r["style"].startswith(("r2-", "r3-")) and tag in r["situation"]]
                key = f"{group}-{tag}-실착" + ("" if season == "fw" else "-ss")
                s = summarize(sel, key)
                if s:
                    out["situations"][key] = s
                    top = ", ".join(f"{k} {v}" for k, v in list(s["slots"].items())[:4])
                    label = "" if season == "fw" else " (SS)"
                    print(f"- {group} {tag} 실착{label}: {s['n']}착장 · 색 있음 {pct(s['with_color'], s['n'])} · {top} · 신발 {s['shoe']}")
    Path("/tmp/codi_point_stats.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    args = sys.argv[1:]
    if "--save" in args:  # 2026-12-31 PR #590 리뷰: 전후 비교를 다시 해 볼 수 있게
        Path(args[args.index("--save") + 1]).write_text(json.dumps(out, ensure_ascii=False, indent=1, sort_keys=True))
    if "--compare" in args:
        compare(json.loads(Path(args[args.index("--compare") + 1]).read_text(encoding="utf-8")), out)


def compare(old, new):
    """전후 숫자 비교 — 차례만 바뀐 것은 같다고 본다(사전 비교). 새 줄·없어진 줄·숫자가 바뀐 줄만 찍는다.

    쓰는 법(조사 파일을 더하기 전후):
      git worktree add /tmp/codi-base <앞 커밋> && (cd /tmp/codi-base && python3 scripts/codi_point_color_stats.py --exclude-test --save /tmp/before.json)
      python3 scripts/codi_point_color_stats.py --exclude-test --compare /tmp/before.json
    """
    old = json.loads(json.dumps(old))  # 키 차례를 버리고 값만 비교
    new = json.loads(json.dumps(new))
    def table(d):
        t = {"rows": d.get("rows")}
        for g in d.get("groups", []):
            t["groups:" + g["label"]] = g
        for part in ("styles", "situations"):
            for k, v in d.get(part, {}).items():
                t[part + ":" + k] = v
        return t
    a, b = table(old), table(new)
    added = sorted(set(b) - set(a))
    removed = sorted(set(a) - set(b))
    changed = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    print("\n## 전후 비교(--compare, 차례만 바뀐 것은 같음)")
    print(f"- 새 줄 {len(added)} · 없어진 줄 {len(removed)} · 숫자가 바뀐 줄 {len(changed)}")
    for k in added:
        print(f"  + {k}")
    for k in removed:
        print(f"  - {k}")
    for k in changed:
        print(f"  * {k}")


if __name__ == "__main__":
    main()
