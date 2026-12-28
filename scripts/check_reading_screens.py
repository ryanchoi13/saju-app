#!/usr/bin/env python3
"""화면에 나가는 풀이 문단을 뽑아 말투를 잰다(2026-12-23). 문장 은행만 재는 check_reading_voice.py 의 짝.

무작위 사람 여러 명의 풀이를 실제 조립기로 만들고 문단 단위로 본다(말랑이 14·15번 기준).
  python3 scripts/check_reading_screens.py                 # 영역별 표
  python3 scripts/check_reading_screens.py --list 문단 오늘  # 한 문단에 같은 끝말이 두 번 나온 문단
  python3 scripts/check_reading_screens.py --list 이웃 테마  # 이웃 문장이 같은 끝말
  python3 scripts/check_reading_screens.py --read 평생 3     # 그대로 읽어 보기
"""
import collections, datetime as dt, html, os, random, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT), str(ROOT / "scripts")]
from check_reading_voice import CONNECT, TERMS_RE, kind                       # noqa: E402

TODAY = dt.date(2026, 12, 23)


def sents(p):
    return [x for x in re.split(r"(?<=[.!?])\s+", p.strip()) if x]


def word(s):
    return s.rstrip(".?!…\"'”’) ").split(" ")[-1]


def people(n, seed=1223):
    from app.engine.core.models import BirthInput
    from app.engine.orchestrator import calculate_myeongri_core
    r = random.Random(seed)
    for _ in range(n):
        g = r.choice(["male", "female"]); b = dt.date(1955, 1, 1) + dt.timedelta(days=r.randrange(18500)); h = r.randrange(24)
        yield g, b, h, calculate_myeongri_core(BirthInput(name="정오", gender=g, birth_date=b, birth_time=dt.time(h, 30)), target_date=TODAY)


BLOCK = re.compile(r"<(p|li|dd|blockquote)\b([^>]*)>(.*?)</\1>", re.S)


def paragraphs(content):
    content = re.sub(r'<div class="lifetime-why">.*?</div>', "", content, flags=re.S)
    out = []
    for _, _, x in BLOCK.findall(content):
        x = re.sub(r"^\s*<strong>.*?</strong>", "", x)          # '이렇게 해 보세요' 같은 머리말은 문장이 아니다
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip()
        ss = [s for s in sents(t) if re.search("[가-힣]", s) and s[-1] in ".?!"]
        if ss:
            out.append(ss)
    return out


def daily(n=40, days=3):
    from app.engine.services import daily_rx
    out = []
    for i, (_, _, _, core) in enumerate(people(n)):
        for k in range(days):
            st = daily_rx.render_day(core, f"chk{i}", TODAY + dt.timedelta(days=k * 7))["story"]
            out += [(i, sents(st["overall"]))] + [(i, sents(s["text"])) for s in st["sections"]]
    return out


def reports(keys, n=30, year=None):
    import main
    out = []
    for i, (g, b, h, _) in enumerate(people(n)):
        user = dict(name="정오", gender=g, birth_year=b.year, birth_month=b.month, birth_day=b.day, sijin_index=((h + 1) // 2) % 12,
                    calendar_type="solar", profile_complete=True)
        for k in keys:
            kw = dict(report_year=year) if year else {}
            c = main.generate_detailed_report(k, "기본", "", "", "정오", user=user, is_unlocked=True, **kw)["content"]
            out += [((i, k), p) for p in paragraphs(c)]
    return out


AREAS = {"오늘": daily, "테마": lambda: reports(["business", "venture", "love", "health", "wealth", "study", "family"], 12),
         "평생": lambda: reports(["daewoon"], 40), "일년": lambda: reports(["sinnian"], 40, 2027)}


def dup(ss):
    c = collections.Counter(word(s) for s in ss)
    return [w for w, k in c.items() if k > 1]


def neighbour(ss):
    return [(a, b) for a, b in zip(ss, ss[1:]) if word(a) == word(b)]


def main_():
    a = sys.argv[1:]
    if a[:1] == ["--list"]:
        seen = collections.Counter()
        for _, ss in AREAS[a[2]]():
            for x in ([(w, " ".join(ss)) for w in dup(ss)] if a[1] == "문단" else [(word(p), f"{p} | {q}") for p, q in neighbour(ss)]):
                seen[x] += 1
        for (w, t), k in seen.most_common():
            print(f"{k}\t[{w}]\t{t}")
        return
    if a[:1] == ["--read"]:
        who = None
        for i, ss in AREAS[a[1]]():
            if i != who:
                who = i; print("\n#####", i)
            print("-", " ".join(ss))
        return
    print("| 화면 | 문단 | 문장 | 한 문단 같은 끝말 | 이웃 같은 끝말 | 이어 주는 말 | 세요 | 입니다 | 용어 |\n|" + "---|" * 9)
    for name in (a or AREAS):
        P = [ss for _, ss in AREAS[name]()]; S = [s for ss in P for s in ss]; pc = lambda f: f"{100 * sum(map(f, S)) / len(S):.1f}%"
        print(f"| {name} | {len(P)} | {len(S)} | {sum(bool(dup(p)) for p in P)} ({100 * sum(bool(dup(p)) for p in P) / len(P):.1f}%) | {sum(len(neighbour(p)) for p in P)} | "
              f"{pc(lambda s: s.startswith(CONNECT))} | {pc(lambda s: kind(s) == '세요')} | {pc(lambda s: kind(s) == '입니다')} | {pc(lambda s: bool(TERMS_RE.search(s)))} |")


if __name__ == "__main__":
    main_()
