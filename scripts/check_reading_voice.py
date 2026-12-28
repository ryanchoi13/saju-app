#!/usr/bin/env python3
"""풀이 문장 말투 검사 (2026-12-22, 말랑이 규칙서 outbox/2026-12-22-11 5절 지표).

문장 은행(backend/app/engine/services/*.py)의 문자열에서 본문 문장을 뽑아
영역별 말투 비율을 잰다. 새 문장을 넣은 뒤 다시 돌려 목표를 넘는지 본다.

  python3 scripts/check_reading_voice.py            # 영역별 표
  python3 scripts/check_reading_voice.py --list 세요 오늘   # 해당 문장 목록
"""
import ast, re, sys, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "backend/app/engine/services"

AREA = {
    "오늘": ["daily", "now_me", "applied_guidance"],
    "테마": ["theme_", "love", "career", "reading_editorial", "wealth", "study",
            "venture", "health", "business_fit", "family"],
    "평생": ["lifetime", "overall_narrative"],
    "일년": ["annual"],
    "궁합": ["compat_copy"],
}
SKIP = {"daily_menu", "menu_", "daily_score"}

HANGUL = re.compile(r"[가-힣]")
SENT_END = re.compile(r"(?<=[.?!…])\s+")
CONNECT = ("그래서", "그럴 땐", "그럴 때", "이때", "다만", "대신", "반대로", "그만큼", "무엇보다",
           "먼저", "그날은", "이번 달은", "그런데", "하지만", "그러니", "그러면", "그리고",
           "또", "덕분에", "그 대신", "그러다", "그렇다고", "물론", "오히려", "게다가", "특히", "마침", "그럴수록")
TERMS_RE = re.compile(
    r"비견|겁재|식신|(?<![가-힣])상관(?!없)|편재|정재|편관|정관|편인|정인|일간|원국|일지|월지|연지|년지|시지|천간|"
    r"(?<![가-힣])지지(?=[ 에의는가를와도·]|$)|십성|대운|(?<![가-힣])세운|"
    r"(?<![가-힣])[충합형파해]\(|(?<![가-힣])[충합][이을]|육합|삼합|방합|"
    r"역마|도화|화개|홍염|백호|괴강|양인|귀인|공망|원진|귀문|신강|신약|용신|희신|기신|조후|오행|"
    r"[목화토금수]\([木火土金水]\)")


def area_of(name):
    if any(name.startswith(s) for s in SKIP):
        return None
    for a, pre in AREA.items():
        if any(name.startswith(p) for p in pre):
            return a
    return None


def strings(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docs = {id(n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)}
    out = []
    for node in ast.walk(tree):
        if id(node) in docs:      # 개발자 설명(docstring)은 화면에 나오지 않는다
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            out.append(node.value)
        elif isinstance(node, ast.JoinedStr):
            out.append("".join(v.value if isinstance(v, ast.Constant) else "{}" for v in node.values))
    # f-string 조각은 JoinedStr로 이미 잡히므로 Constant 중복은 set에서 걸러짐
    return out


NOTE = re.compile(r"⟦[^⟦⟧]*⟧")      # 칸 끝 '풀이 근거'로 옮겨지는 말(theme_voice.lift_notes) — 본문이 아니다


def sentences(s):
    s = NOTE.sub("", s)
    if not HANGUL.search(s) or "<" in s and ">" in s:
        return []
    out = []
    for part in SENT_END.split(s.strip()):
        part = part.strip()
        if len(part) >= 10 and part[-1] in ".?!" and HANGUL.search(part):
            out.append(part)
    return out


def kind(sent):
    t = sent.rstrip(".?!…\"'”’) ")
    if t.endswith("세요"):
        return "세요"
    if t.endswith("니다") or t.endswith("니까"):
        return "입니다"
    if t.endswith("요"):
        return "해요"
    if t.endswith("다"):
        return "다"
    return "기타"


def collect():
    data = collections.defaultdict(list)   # area -> [(file, sent, paragraph_index)]
    paras = collections.defaultdict(list)  # area -> [list of sentences]
    for p in sorted(SRC.glob("*.py")):
        a = area_of(p.stem)
        if not a:
            continue
        seen = set()
        for s in strings(p):
            ss = sentences(s)
            if len(ss) >= 2 and tuple(ss) not in seen:
                paras[a].append((p.stem, ss))
            seen.add(tuple(ss))
            for x in ss:
                if (p.stem, x) in seen:
                    continue
                seen.add((p.stem, x))
                data[a].append((p.stem, x))
    return data, paras


def triples(paras):
    n = 0
    hits = []
    for f, ss in paras:
        ks = [kind(x) for x in ss]
        for i in range(len(ks) - 2):
            if ks[i] == ks[i + 1] == ks[i + 2] and ks[i] in ("세요", "입니다", "다"):
                n += 1
                hits.append((f, ss[i:i + 3]))
                break
    return n, hits


def table():
    data, paras = collect()
    rows = []
    hdr = ["지표"] + list(AREA)
    def pct(a, fn):
        xs = data[a]
        return f"{100*sum(1 for _, s in xs if fn(s))/max(1,len(xs)):.1f}%"
    rows.append(["문장 수"] + [str(len(data[a])) for a in AREA])
    rows.append(["평균 길이"] + [f"{sum(len(s) for _,s in data[a])/max(1,len(data[a])):.0f}자" for a in AREA])
    rows.append(["20자 미만"] + [pct(a, lambda s: len(s) < 20) for a in AREA])
    rows.append(["50자 초과"] + [pct(a, lambda s: len(s) > 50) for a in AREA])
    for k in ("세요", "입니다", "해요", "다"):
        rows.append([k] + [pct(a, lambda s, k=k: kind(s) == k) for a in AREA])
    rows.append(["접속 시작"] + [pct(a, lambda s: s.startswith(CONNECT)) for a in AREA])
    rows.append(["명리 용어"] + [pct(a, lambda s: bool(TERMS_RE.search(s))) for a in AREA])
    rows.append(["기운/흐름"] + [pct(a, lambda s: "기운" in s or "흐름" in s) for a in AREA])
    rows.append(["같은 어미 3연속(문단)"] + [str(triples(paras[a])[0]) for a in AREA])
    # 12/22 말랑이 14번: 끝 낱말 상위 1개 비율(12% 이하), 이웃 문장 같은 끝 낱말(문단 수)
    def word(x):
        return x.rstrip(".?!…\"'”’)⟧ ").split(" ")[-1]
    def top1(a):
        c = collections.Counter(word(x) for _, x in data[a])
        k, v = c.most_common(1)[0]
        return f"{k} {100*v/max(1,len(data[a])):.1f}%"
    rows.append(["끝 낱말 상위 1개"] + [top1(a) for a in AREA])
    rows.append(["좋아요 끝"] + [pct(a, lambda s: word(s) == "좋아요") for a in AREA])
    rows.append(["이웃 같은 끝 낱말(문단)"] + [str(sum(1 for _, ss in paras[a] if any(word(x) == word(y) for x, y in zip(ss, ss[1:])))) for a in AREA])
    w = [max(len(r[i]) for r in rows + [hdr]) for i in range(len(hdr))]
    print("| " + " | ".join(hdr) + " |")
    print("|" + "|".join("---" for _ in hdr) + "|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    total = sum(len(data[a]) for a in AREA)
    print(f"\n본문 문장 합계 {total}")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--list":
        data, paras = collect()
        k, a = sys.argv[2], sys.argv[3]
        if k == "3연속":
            for f, ss in triples(paras[a])[1]:
                print(f, " / ".join(ss))
        else:
            for f, s in data[a]:
                if kind(s) == k:
                    print(f"{f}\t{s}")
    else:
        table()
