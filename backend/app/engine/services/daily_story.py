"""오늘의 이야기 v2 조립기 — 길흉 등급(daily_score.evaluate)과 근거 카드(daily_rx)를 이어받아 본문을 만든다.

구조(「오늘의 이야기 본문 재구성안」 §3, 「은행 v4·v5 보고」 §3):
  제목       = TITLE[evidence_key][i]  (LEAD 와 같은 i)
  총운       = LEAD.scene(2문장) + SECOND[순접]? + SECOND[역접]? + SECOND[몸]? + (LEAD.advice | ATTITUDE[등급])
  분야 4     = 금전 · 애정·관계 · 일 · 건강.  결(좋음/보통/주의)은 분야 편차 + 등급 보정으로 정한다.
               보통 = DOMAIN 2문장 + GOD_COLOR(십성 색, topic 이 겹칠 때만) / 좋음·주의 = DOMAIN 3문장 (+ EXTRA, 튀는 분야)
               애정·관계 = 첫 문장 뒤에 LOVE[신호] (남 재성 / 여 관성 / 도화 / 일지 육합·충)
  마무리     = CLOSE[등급]. 보통엔 없음.

선택은 결정론이다. 변형 회전은 daily_rx 의 30일 이력(recent)으로 한다 — 안 쓴 변형을 은행 순서대로 먼저, 다 썼으면
가장 오래전에 쓴 것부터. 이력은 daily_rx._history 가 RX_EPOCH 부터 같은 규칙으로 다시 돌려 복원하므로 어느 날 계산해도
지난날이 같게 나온다(저장 없음). 이력 항목은 ("story", 구분, 번호) 꼴로 카드 문장 이력과 같은 목록에 섞여 들어간다.

조립 검사(조합에서 거르고, 마지막에 단언): 인접 문장 말끝 다름 · "오늘" <3(문단) · 명사 반복 없음 · 조각 첫 어절 다름 ·
"~날" 말끝 분야 ≤1·총운 ≤2·본문 ≤6 · "~면 됩니다" ≤3 · 기운 ≤1 · 쪽/결 ≤2 · 법이죠 ≤1 · 금지 어휘 0 ·
좋음 등급에 미지근 관용구 0 · 카드 분야 문장과 명사 2개 이상 겹침 없음 · 총운이 몸을 말한 날엔 건강 보통 '평온' 변형 회피.
"""
from __future__ import annotations

import collections
import re
from datetime import date

from app.engine.core.models import MyeongriCoreResult
from app.engine.facts.ten_gods import get_ten_god
from app.engine.facts.twelve_stages import get_twelve_stage
from app.engine.services import daily_score, daily_shinsal
from app.engine.services import daily_story_bank as B

STORY_VERSION = "dalha-daily-story-v2-bank5-spine"
SECTION_ORDER = (("money", "금전"), ("love", "애정·관계"), ("work", "일"), ("health", "건강"))
USE_ELEMENT = "story"        # recent 목록의 element 자리

GOOD = set(B.GOOD)
# 11/13 신살 결(daily_shinsal)의 제목·총운 앞부분을 같은 꼴로 합쳐 읽는다. 키는 "신살 역마"처럼 붙어 은행 키와 겹치지 않는다.
TITLES = {**B.TITLE, **daily_shinsal.TITLE}
LEADS = {**B.LEAD, **daily_shinsal.LEAD}
TIE_PRIORITY = ["천을귀인", "문창", "삼합", "일간 천간합", "day지 육합", "month지 육합", "year지 육합", "hour지 육합",
                "일간 천간충", "day지 충", "month지 충", "year지 충", "hour지 충", "day지 형", "month지 형"]
ALIAS = {"12운성 birth": "12운성 up", "12운성 official": "12운성 up", "12운성 prosperity": "12운성 up",
         "12운성 death": "12운성 down", "12운성 tomb": "12운성 down", "12운성 extinction": "12운성 down",
         "day지 반합": "반합", "month지 반합": "반합", "year지 반합": "반합", "hour지 반합": "반합"}
NOUNS = ["혼자", "저녁", "결정", "약속", "말", "몸", "급해", "사람", "실수", "고집"]
KEYWORDS = ["세게", "끝까지", "호감", "한 박자", "저녁", "안부", "혼자", "결정", "약속", "밥", "서운", "정해", r"마음이? 편",
            "지갑", "숫자", "어깨", "잠", "화면", "따뜻한", "걷", "비교", "내일", "하루 묵", "저절로", "일찍", "급해", "선배", "어른", "듣", "머리"]
CROSS = ["짜증", "서두르", "실수", "고집", "윗사람", "선배", "조언", "하는 만큼"]
# 총운 첫 요소가 어느 분야 이야기인지 → 그 분야의 보통 문단은 '평온' 변형을 피한다
KEY_DOMAIN = {"month지 충": "일", "month지 형": "일", "month지 육합": "일",
              "day지 충": "애정·관계", "day지 형": "애정·관계", "일간 천간충": "애정·관계", "일간 천간극": "일",
              "year지 충": "애정·관계", "year지 형": "애정·관계"}
RX_CALM = ["조용한 편", "조용히", "특별한 일", "큰 움직임"]
CALM = ["평소대로", "평소와 비슷", "평소와 같은", "특별한 신호", "조용한 하루", "편하게 지내는", "오래 알던", "고르게 가는"]
BODY_WORDS = re.compile("넘치|에너지|힘이 나|가볍|체력")
DAY = re.compile(B.DAY_END_RE)
BAN = re.compile(B.BANNED_RE)
MYEON = re.compile(r"면 돼요")
MYEON_MAX = 3
GYEOL = re.compile(r"쪽|(?<!해)결(?!정|과|론|제|단|국|핍)")
CARD_STOP = {"오늘", "오늘은", "하루", "사람", "것", "때", "하나"}
_PARTICLE = re.compile(r"(으로|에서|에게|까지|부터|이나|이든|처럼|보다|만큼|은|는|이|가|을|를|의|에|도|과|와|로|만|엔|에는)$")
_VERBISH = re.compile(r"(세요|어요|아요|해요|니다|네요|지만|해서|하면|으면|면|날이에요|날이네요|날입니다)$")
# 도화: 원국 연지·일지의 삼합 국에 대한 목욕지. 오늘 일지가 거기 닿으면 애정 신호 '도화'.
_PEACH = {"申": "酉", "子": "酉", "辰": "酉", "寅": "卯", "午": "卯", "戌": "卯",
          "巳": "午", "酉": "午", "丑": "午", "亥": "子", "卯": "子", "未": "子"}


# ---------------------------------------------------------------------------
# 작은 도구
# ---------------------------------------------------------------------------
def sents(s: str) -> list[str]:
    return [x for x in re.split(r"(?<=[.!?])\s+", s.strip()) if x]


def ending(s: str) -> str:
    """이웃 문장 어미 비교용. 12/22 해요체 통일 뒤로는 '요'만 보면 모든 문장이 같아지므로 끝 두세 글자로 가른다."""
    last = s.rstrip(". ").split(" ")[-1]
    for e in ("거예요", "이에요", "예요", "네요", "죠", "좋아요", "나아요", "든든해요"):
        if last.endswith(e):
            return e
    return last[-2:]


# 12/13 흐름: 둘째 문장 조각의 연결어는 앞 문장을 모르는 채 은행에 박혀 있어서 "그래도… 다만…"처럼 꺾는 말이 겹치거나,
# 꺾이는 자리에 연결어가 없었다. 조각 앞의 연결어는 떼고, 조립에서 방향이 처음 꺾이는 자리에만 하나 붙인다.
_CONN = re.compile(r"^(게다가|여기에|거기다|거기에 더해|덧붙이면|한 가지 더|덤으로|그래도|다만|물론|그런데|그렇다고|그 와중에|다행히|단(?=,))\s*,?\s*")
_SELF_TURN = re.compile(r"^좋은 날이어도")      # 문장 안에 이미 꺾는 말이 들어 있는 조각


def _bare(text: str) -> str:
    return _CONN.sub("", text, count=1)


def _flow(top: str | None, sec: str | None, opp: str | None, body: str | None) -> list[str]:
    """줄기와 같은 방향 조각을 먼저, 반대 방향 조각을 뒤에 모으고 처음 꺾이는 자리에만 연결어(다만/그래도)를 붙인다.
    몸 조각은 늘 흉 쪽이라, 줄기가 흉이면 앞 무리에, 길이면 꺾인 뒤 무리에 들어간다."""
    lead_dir = top or "길"
    pieces = [(t, d) for t, d in ((sec, lead_dir), (opp, "흉" if lead_dir == "길" else "길"), (body, "흉")) if t]
    out = [_bare(t) for t, d in pieces if d == lead_dir]
    for i, t in enumerate([t for t, d in pieces if d != lead_dir]):
        if _SELF_TURN.match(t):
            out.append(t)
        elif i == 0:
            out.append(("다만 " if lead_dir == "길" else "그래도 ") + _bare(t))
        else:
            out.append(_bare(t))
    return out


# 12/22 문장 연결: 조언이 장면 바로 뒤에 올 때만 '그러니'로 잇는다. 사이에 다른 이야기(순접·역접 조각)가 끼면
# 앞말의 결론이 아니게 되므로 붙이지 않는다.
_SELF_LINKED = re.compile(r"^(오늘 같은 날|이런 날|그러니|그래도|다만|그 기준|안 좋은 날|힘든 하루|평소 하던)")
_NO_SO = re.compile(r"(면 돼요|안전해요|아니에요)\.$")
_ATT_SO = ("오늘은 조심스럽게", "급한 것 하나만")       # 하루 전체를 두고 하는 말이라 사이에 흉 조각이 있어도 이어진다


def _link_tail(scene: str, mid: list[str], kind: str, tail: str, top: str | None) -> str:
    if _SELF_LINKED.match(tail):
        return tail
    if kind == "advice":
        ok = not mid and not _NO_SO.search(scene)
    else:
        ok = top == "흉" and tail.startswith(_ATT_SO) and not any(m.startswith("그래도 ") for m in mid)
    return "그러니 " + tail if ok else tail


# 하루 풀이에서 같은 연결어가 몰리지 않게: 문단에 한 번, 하루에 두 번까지. 넘치면 연결어만 뗀다(문장은 그대로).
_LINK = re.compile(r"^(그러니|그럴 땐|특히|이참에) ")
_LINKED = re.compile(r"^(그럴 땐|이때|이럴 때) ")
LINK_DAY_MAX = 2


def _thin_links(text: str, seen: dict[str, int]) -> str:
    out, here = [], set()
    for x in sents(text):
        m = _LINK.match(x)
        if m:
            w = m.group(1)
            if w in here or seen.get(w, 0) >= LINK_DAY_MAX:
                x = x[m.end():]
            else:
                here.add(w)
                seen[w] = seen.get(w, 0) + 1
        out.append(x)
    return " ".join(out)


# 같은 뜻을 되풀이하는 조각: 둘 다 같은 주제에 걸리면 한 번만 말한다
_SAME_POINT = tuple(re.compile(x) for x in (
    r"부딪|마찰|날이 서|말이 어긋", r"손발이|뜻이 (잘 )?맞|마음이 (잘 )?맞|말까지 잘 통|호흡이 잘", r"신경 쓰이|신경이 쓰이",
    r"조언을|도와주는|도움을 주는", r"돈|재물|주머니|금전", r"사이가 좋|마음이 잘 통|대인 관계|사람 사이|마음이 어긋|말끝이 날카|짜증",
    r"변수|계획이 틀어", r"무겁게 느껴|금방 지쳐"))
_PAIR_POINT = {"애정·관계": re.compile(r"마음이 잘|인연|부딪|엇나|맞서|상처|사이가 좋|대인 관계|사람 사이|마음이 어긋|말끝이 날카|짜증")}


def _repeats(a: str, b: str) -> bool:
    return any(r.search(a) and r.search(b) for r in _SAME_POINT)


def _drop_echo(dom: str, lead_line: str, seq: list[str]) -> list[str]:
    """이유 문장("하루 전체로는 좋아도 돈 문제가 …") 바로 뒤에서 같은 말을 다시 하는 첫 문장은 뺀다."""
    r = _PAIR_POINT.get(dom)
    same = (r.search(lead_line) and r.search(seq[0])) if r else _repeats(lead_line, seq[0])
    return seq[1:] if same and len(seq) >= 3 and len(seq[0]) <= 26 else seq


def _twice(par: str, base: str = "") -> bool:
    """12/23 말랑이 14번: 한 문단에 같은 끝말은 한 번. base(정오님이 고른 장면)에 원래 들어 있던 겹침은 세지 않는다."""
    words = lambda t: collections.Counter(x.rstrip(".?! ").split(" ")[-1] for x in sents(t))      # noqa: E731
    own = words(base)
    return any(n > max(1, own[w]) for w, n in words(par).items())


# 총운이 한 말을 분야·맺음이 거의 그대로 되풀이하는지: 이어진 두 낱말(앞 두 글자)이 같으면 되풀이로 본다.
# 흔해서 되풀이로 들리지 않는 짝은 뺀다(180일치를 읽고 골랐다, 12/23).
_PAIR_OK = {("가까", "사람"), ("혼자", "하는"), ("중요", "일을"), ("중요", "결정"), ("두면", "마음"), ("하는", "일에"), ("하는", "일은")}


def _pairs(text: str) -> set[tuple[str, str]]:
    out = set()
    for s in sents(text):
        w = [x[:2] for x in re.findall(r"[가-힣]{2,}", s)]
        out |= {(a, b) for a, b in zip(w, w[1:]) if not {"오늘", "하루"} & {a, b}}
    return out - _PAIR_OK


def _adjacent_ok(ss: list[str]) -> bool:
    return all(ending(a) != ending(b) or any((a + " " + b) in g for g in B.GOLD) for a, b in zip(ss, ss[1:]))


def n_day(par: str) -> int:
    return sum(1 for x in sents(par) if DAY.search(x))


def _today_ok(par: str) -> bool:
    return par.count("오늘") < 3


def _nouns_of(seg: str) -> set[str]:
    return {n for n in NOUNS if re.search(n + r"(?!끝|끔)", seg)}


def _noun_clash(segs: list[str]) -> str | None:
    seen: dict[str, str] = {}
    for seg in segs:
        for n in _nouns_of(seg):
            if n in seen and seen[n] is not seg:
                return n
            seen[n] = seg
    return None


# 11/10 조합 검토(150일치) — 문장을 고르는 단계에서 막는 것들
FATIGUE = re.compile("피곤|지치|지쳐|힘이 (먼저 )?빠|기운이 빠|무거|컨디션까지|한 박자 늦게 따라")
PEOPLE_POS = re.compile("말까지 잘 통|손발이 (잘 )?맞|어울리기 좋|뜻을 모으|마음이 (잘 )?맞|마음이 통|사람들과 (사이가|마음)")
BODY_POS = re.compile("몸이 (가볍|먼저 깨어|생각보다 가볍)|체력도 채워|아침부터 몸이 가벼")
STEM_STOP = {"오늘", "하루", "오늘은", "오늘의", "날입", "날이", "있습", "좋습", "그래", "평소"}
CLOSE_DOMAIN = {"일": re.compile("일이 (순조|잘 풀)|일도 잘|일이 술술"), "금전": re.compile("돈이 (잘|들어)|재물"),
                "애정·관계": re.compile("사람(들)?과 (잘|사이)|관계가 (좋|풀)"), "건강": re.compile("몸이 (가볍|개운)|컨디션이 좋")}


def _stems(text: str) -> set[str]:
    return {w[:2] for w in re.findall(r"[가-힣]{2,}", text)} - STEM_STOP


def _echoes_title(title: str, tail: str) -> bool:
    """맺는 태도·조언 문장이 제목을 되풀이하는지(예: 제목 '중요한 일 하나를 밀어 볼 만한 날' + '미뤄 둔 중요한 일 하나를 오늘 밀어 보는 게 낫습니다')."""
    return len(_stems(title) & _stems(tail)) >= 3


def _first_word_clash(segs: list[str]) -> bool:
    fw = [s.split(" ")[0] for s in segs]
    return len(fw) != len(set(fw))


def _words(s: str) -> set[str]:
    return set(re.findall(r"[가-힣]{2,}", s))


def _similar(a: str, b: str) -> bool:
    return len(_words(a) & _words(b)) >= 3 or any(re.search(k, a) and re.search(k, b) for k in KEYWORDS)


def card_nouns(text: str | None) -> set[str]:
    """카드 분야 문장의 명사 후보: 2자 이상 한글 어절에서 조사·어미를 떼고 상투어를 뺀 것."""
    out = set()
    for w in re.findall(r"[가-힣]{2,}", text or ""):
        w = _PARTICLE.sub("", w)
        if len(w) >= 2 and w not in CARD_STOP and not _VERBISH.search(w):
            out.add(w)
    return out


def _fit_order(items, key: str, grade: str) -> list[str]:
    # 12/13: 근거에 맞는 조각만 쓴다. fits 가 빈 땜빵 조각("아주 막힌 날은 아니어서…", "한 가지 더, 작은 일이…")은
    # 말하는 내용 없이 흐름만 끊고 줄기 문장을 되풀이해서, 맞는 조각이 없으면 그 자리를 비운다.
    items = [x for x in items if B.grade_ok(x, grade)]
    return [x["text"] for x in items if key in x["fits"]] or [None]


def _order(n: int, recent, kind: str) -> list[int]:
    """0..n-1 을 회전 순서로: 최근 30일에 안 쓴 것(은행 순서) → 가장 오래전에 쓴 것부터."""
    last_pos = {}
    for pos, (e, k, i) in enumerate(recent):
        if e == USE_ELEMENT and k == kind:
            last_pos[i] = pos
    return sorted(range(n), key=lambda i: last_pos.get(i, -1))


# ---------------------------------------------------------------------------
# 입력 유도 — evaluate() 결과 → 조립 입력
# ---------------------------------------------------------------------------
STORY_DOMAIN = {"금전": "금전", "사람": "애정·관계", "일": "일", "건강": "건강"}


def rule_tiers(ev: dict) -> dict[str, str]:
    """분야 결(11/10 규칙표). evaluate 결과에 domain_rules 가 없으면(옛 호출) 편차 방식으로."""
    rules = ev.get("domain_rules")
    if not rules:
        return domain_tiers(ev["domain"], ev["grade"])
    return {STORY_DOMAIN[k]: v["tier"] for k, v in rules.items()}


def domain_tiers(deltas: dict, grade: str) -> dict[str, str]:
    """분야 결: 편차 + 등급 보정(좋음·아주 좋음 +3 / 주의·나쁨 −3) → ≥+6 좋음, ≤−6 주의, 그 밖 보통."""
    adj = 3 if grade in GOOD else (-3 if grade in ("주의", "나쁨") else 0)
    out = {}
    for dom, d in (("금전", "금전"), ("애정·관계", "사람"), ("일", "일"), ("건강", "건강")):
        t = deltas.get(d, 0) + adj
        out[dom] = "좋음" if t >= 6 else ("주의" if t <= -6 else "보통")
    return out


def love_signal(items, god: str | None, gender: str | None, natal_branches: tuple[str, ...], day_branch: str) -> str | None:
    """애정·관계 둘째 문장 신호. 일지 육합 > 일지 충 > 일진 십성(남 재성·여 관성) > 도화."""
    names = {ALIAS.get(n, n) for n, _ in items}
    if "day지 육합" in names:
        return "일지 육합"
    if "day지 충" in names:
        return "일지 충"
    if gender == "female" and god in ("direct_officer", "seven_killings"):
        return "관성"
    if gender != "female" and god in ("direct_wealth", "indirect_wealth"):
        return "재성"
    if any(_PEACH.get(b) == day_branch for b in natal_branches):
        return "도화"
    return None


def rx_spine(items, grade):
    from app.engine.services.daily_rx import spine_item
    return spine_item(items, grade)


def derive(core: MyeongriCoreResult, ev: dict, rx: dict, d: date, gender: str | None) -> dict:
    pillars = core.natal_facts.pillars
    dm = pillars["day"].stem
    gj = daily_score.day_ganji(d)
    god = get_ten_god(dm, gj[0]).value
    stage = get_twelve_stage(dm, gj[1]).value
    items = [(ALIAS.get(n, n), w) for n, w in ev["items"]]
    grade = ev["grade"]
    if ev["confidence"] == "약":
        key, top_sign, rest = "잔잔", None, []
    else:
        top = rx_spine(items, grade)                      # 11/9: 제목·총운도 같은 줄기에서(daily_rx.spine_item)
        key, top_sign = top[0], ("길" if top[1] > 0 else "흉")
        rest = [x for x in items if x != top]
    if key not in LEADS:
        key = "잔잔"
    shinsal = rx.get("shinsal")
    if shinsal:                                           # 11/13 신살이 줄기를 맡는 날: 원래 줄기는 보조 문장 후보로 내려간다
        key, rest = shinsal["key"], list(items)
        top_sign = {"길": "길", "흉": "흉"}.get(shinsal["tone"], top_sign)

    def pick(sign, min_w):
        c = [x for x in rest if (x[1] > 0) == (sign == "길") and abs(x[1]) >= min_w]
        if not c:
            return None
        c.sort(key=lambda x: (-abs(x[1]), TIE_PRIORITY.index(x[0]) if x[0] in TIE_PRIORITY else 99))
        return c[0]

    same = pick(top_sign, 4) if top_sign else None
    opp = pick("흉" if top_sign == "길" else "길", 6) if top_sign else None
    health = ev["domain"].get("건강", 0)
    body = health <= -4 or (stage in ("tomb", "death", "extinction") and health <= 0)
    tiers = rule_tiers(ev)
    score = {"금전": ev["domain"].get("금전", 0), "애정·관계": ev["domain"].get("사람", 0),
             "일": ev["domain"].get("일", 0), "건강": health}
    rules = ev.get("domain_rules") or {}
    lean = {STORY_DOMAIN[k]: v.get("lean") for k, v in rules.items()}
    reasons = {STORY_DOMAIN[k]: v for k, v in rules.items()}
    standout: tuple = ()
    if ev.get("standout"):
        standout = (STORY_DOMAIN.get(ev["standout"][0], ev["standout"][0]),)
    elif not rules:
        cand = [x for x in tiers if tiers[x] != "보통"]
        if cand:
            m = max(abs(score[x]) for x in cand)
            standout = tuple(x for x in cand if abs(score[x]) == m)
    natal_branches = tuple(pillars[p].branch for p in ("year", "day") if pillars.get(p))
    love = love_signal(items, god, gender, natal_branches, gj[1])
    card_ev = rx.get("evidence_text") or ""
    note = rx.get("domain_note") or None
    card = {}
    if note:
        card[note["domain"].replace("사람", "애정·관계")] = card_nouns(note["text"])
    rx_domain = {"돈": "금전", "일": "일", "사람": "애정·관계", "몸": "건강"}.get(rx.get("rx_scene") or "")
    return dict(date=d, grade=grade, evidence=key, rx_domain=rx_domain, top_sign=top_sign, god=god, stage=stage,
                same=same, opp=opp, body_flag=body, domains=tiers, lean=lean, reasons=reasons, deltas=score, standout=standout, love=love, shinsal=shinsal,
                card_first_words=(card_ev.split(" ")[0],) if card_ev else (), card_nouns=card, items=items)


# ---------------------------------------------------------------------------
# 조립
# ---------------------------------------------------------------------------
def _build_general(day: dict, recent) -> tuple[str, int, dict, list]:
    grade, key = day["grade"], day["evidence"]
    uses = []
    order = _order(len(LEADS[key]), recent, f"lead:{key}")           # 안 쓴 것(은행 순서) → 오래전에 쓴 것
    used = {j for e, k, j in recent if e == USE_ELEMENT and k == f"lead:{key}"}
    lead_all = [(i, LEADS[key][i]) for i in order]
    lead_v = [(i, v) for i, v in lead_all if B.grade_ok(v, grade)] or lead_all
    fresh_v = [(i, v) for i, v in lead_v if i not in used] or lead_v
    lead_v = [(i, v) for i, v in fresh_v if TITLES[key][i]["text"].split(" ")[0] not in day["card_first_words"]] or fresh_v
    top = day["top_sign"]
    same_list = _fit_order(B.SECOND[("길" if day["same"][1] > 0 else "흉") + "_순접"], day["same"][0], grade) if day["same"] else [None]
    shinsal = day.get("shinsal")
    if shinsal:
        # 카드 근거와 다른 벌만 쓴다(같은 벌이면 홈 카드와 총운이 같은 말을 한다). 조립이 안 되면 daily_rx 가 벌을 바꿔 다시 부른다
        pref = daily_shinsal.lead_index(shinsal["tone"], shinsal.get("variant", 0))
        lead_v = [(i, v) for i, v in lead_all if i == pref]
        if day["same"]:                                    # 줄기에서 내려온 억부·결핍 이유를 말하는 문장을 앞세운다
            same_list = daily_shinsal.reason_second(day["same"], day["date"]) + same_list
    opp_list = _fit_order(B.SECOND[("길" if day["opp"][1] > 0 else "흉") + "_역접"], day["opp"][0], grade) if day["opp"] else [None]
    body_group = ("순접" if top == "흉" else "역접") if day["body_flag"] else None
    body_list = ([x["text"] for x in B.SECOND["몸"][body_group] if B.grade_ok(x, grade)] + [None]) if body_group else [None]
    use_att = (day["date"].year * 1000 + day["date"].timetuple().tm_yday) % 2 == 1
    att_all = B.ATTITUDE[grade]
    att_idx = [i for i in _order(len(att_all), recent, f"att:{grade}")
               if not (top == "흉" and re.search("평소 하던 대로|늘 하던 리듬", att_all[i]))]
    # 느슨하게 하는 단계: 0 그대로 → 1 역접 생략 허용 → 2 순접도 생략 허용 → 3 태도·advice 둘 다 후보
    # 12/23: 단계마다 같은 끝말이 겹치지 않는 조합을 먼저 찾고(strict), 없으면 예전대로 고른다.
    for relax, strict in ((r, s) for r in range(4) for s in (True, False)):
        opps = opp_list + ([None] if relax >= 1 and opp_list != [None] else [])
        sames = same_list + ([None] if relax >= 2 and same_list != [None] else [])
        for li, lead in lead_v:
            tails = [("ATTITUDE", i, att_all[i]) for i in att_idx] if use_att else [("advice", 0, lead["advice"])]
            if relax >= 3:
                tails = tails + ([("advice", 0, lead["advice"])] if use_att else [("ATTITUDE", i, att_all[i]) for i in att_idx])
            for sec in sames:
                for opp in opps:
                    for body in body_list:
                        for kind, ti, tail in tails:
                            mid = _flow(top, sec, opp, body)
                            segs = [lead["scene"]] + mid + [_link_tail(lead["scene"], mid, kind, tail, top)]
                            if relax < 3 and any(_repeats(a, b) for k, a in enumerate(segs[:-1]) for b in segs[k + 1:-1]):
                                continue                 # 장면이 한 말을 둘째 문장이 되풀이("부딪힐 수 있고 … 사소하게 부딪히는 일이")
                            par = " ".join(segs)
                            ss = sents(par)
                            if not _adjacent_ok(ss) or not _today_ok(par) or (strict and _twice(par, lead["scene"])):
                                continue
                            if _noun_clash(segs) or _first_word_clash(segs[1:]):
                                continue
                            if "기운" in par and key != "day지 충":
                                continue
                            if n_day(par) > 2:           # scene 첫 문장 + 정오님 문장 1개까지
                                continue
                            if relax < 3 and _echoes_title(TITLES[key][li]["text"], tail):
                                continue
                            fat = sum(bool(FATIGUE.search(x)) for x in sents(" ".join(segs))[1:])
                            if relax < 3 and fat >= 2:
                                continue                 # 피로 이야기를 두 번("게다가 저녁엔 힘이 빠져서…" + "덧붙이면 몸이 쉽게 피곤해서…")
                            rest = " ".join(segs[1:])
                            if relax < 3 and PEOPLE_POS.search(rest) and day["domains"].get("애정·관계") == "주의":
                                continue                 # 총운은 "사람과 잘 통한다"인데 애정 문단은 주의
                            if relax < 3 and BODY_POS.search(rest) and day["domains"].get("건강") == "주의":
                                continue
                            uses.append((USE_ELEMENT, f"lead:{key}", li))
                            if kind == "ATTITUDE":
                                uses.append((USE_ELEMENT, f"att:{grade}", ti))
                            return par, li, dict(lead=li, same=sec, opp=opp, body=body, tail=kind, tail_i=ti, relax=relax), uses
    raise RuntimeError("총운 조립 실패 " + key)


def _build_domain(day: dict, dom: str, recent) -> tuple[str, dict, list]:
    """같은 끝말이 겹치지 않는 문단을 먼저 찾고, 없으면 예전 기준으로 고른다(12/23)."""
    spent = day["_myeon"]
    try:
        return _domain_par(day, dom, recent, strict=True)
    except RuntimeError:
        day["_myeon"] = spent
        return _domain_par(day, dom, recent, strict=False)


def _domain_par(day: dict, dom: str, recent, strict: bool) -> tuple[str, dict, list]:
    g, grade = day["domains"][dom], day["grade"]
    standout = dom in day["standout"]
    love = day["love"] if dom == "애정·관계" else None
    cn = day["card_nouns"].get(dom, set())
    ln = (day.get("lean") or {}).get(dom) if g == "보통" else None
    pool_key = f"보통{ln}" if ln and f"보통{ln}" in B.DOMAIN[dom] else g     # 11/10 기울기 있는 보통
    paras_all = B.DOMAIN[dom][pool_key]
    order = _order(len(paras_all), recent, f"para:{dom}:{pool_key}")
    paras = [(pi, paras_all[pi]) for pi in order if B.grade_ok(paras_all[pi], grade)]
    if g == "보통" and day.get("rx_domain") == dom:
        # 11/9: '오늘은 이렇게'가 이 분야를 말하는 날, 분야 문단이 "조용한 편·평소대로"라고 하면 앞뒤가 어긋난다
        lively = [(pi, p) for pi, p in paras if not any(c in p["text"] for c in CALM + RX_CALM)]
        paras = lively or paras
    bad_keys = [day["evidence"]] + [x[0] for x in (day["same"], day["opp"]) if x and x[1] < 0]
    for pi, p in paras:
        ss = sents(p["text"])
        if any(k in p["text"] and k in day["_general"] for k in CROSS):
            continue
        if dom == "건강" and g == "보통" and day["_body_mentioned"] and any(c in p["text"] for c in ("비슷", "특별한 신호", "평소와 같은")):
            continue
        if g == "보통" and any(KEY_DOMAIN.get(k) == dom for k in bad_keys) and any(c in p["text"] for c in CALM):
            continue
        love_opts = [x["text"] for x in B.LOVE[love] if B.grade_ok(x, grade)] if love else [None]
        if love != "일지 충" and (pool_key in ("보통아래", "주의") or any(c in p["text"] for c in CALM)):
            love_opts = [None]   # 11/10 검토: 아래로 기운·주의·"특별한 신호 없음" 문단에 "특히 … 잘 맞습니다"가 붙지 않게
        if standout and g != "보통":
            ex_all = B.DOMAIN_EXTRA[dom][g]
            extra_opts = [(i, ex_all[i]["text"]) for i in _order(len(ex_all), recent, f"extra:{dom}:{g}") if B.grade_ok(ex_all[i], grade)]
        else:
            extra_opts = [(None, None)]
        if g == "보통":
            gc = [c for c in B.GOD_COLOR[day["god"]][dom] if B.grade_ok(c, grade)]
            if day["_body_mentioned"]:
                gc = [c for c in gc if not BODY_WORDS.search(c["text"])]
            gc = [c for c in gc if set(c["topic"]) & set(p["topics"])]      # 주제가 겹칠 때만, 아니면 생략
            cols = [c["text"] for c in gc if c["tone"] == "neutral"] or [c["text"] for c in gc if c["tone"] == "warm"] or [None]
            if cols != [None]:
                cols = cols + [None]
        else:
            cols = [None]
        if pool_key == "보통아래":            # 아래로 기운 문단 뒤에 좋은 이야기를 덧붙일 때는 '특히'가 아니라 '대신'
            cols = [c and re.sub(r"^특히 ", "대신 ", c) for c in cols]
        if love == "도화" and "조용히" in p["text"]:
            love_opts = [None]               # "조용히 보내기 좋은 날" 바로 뒤에 "사람들 눈에 잘 띄는 편"이 오지 않게
        if strict and None not in love_opts:
            love_opts = love_opts + [None]
        for lv in love_opts:
            for ei, ex in extra_opts:
                for col in cols:
                    at = 2 if len(ss) > 1 and _LINKED.match(ss[1]) else 1      # '그럴 땐 …'은 앞 문장의 상황을 받으므로 붙여 둔다
                    rest = list(ss[at:])
                    if lv and rest and re.search(r"(면 돼요|안전해요)\.$", lv):
                        rest[0] = _LINK.sub("", rest[0])                       # 조언 뒤의 조언은 '그러니'로 잇지 않는다
                    seq = ss[:at] + ([lv] if lv else []) + rest + ([ex] if ex else []) + ([col] if col else [])
                    par = " ".join(seq)
                    if not _adjacent_ok(seq) or not _today_ok(par):
                        continue
                    if n_day(par) > 1:                                      # 분야 문단 "~날" 말끝 ≤1
                        continue
                    if col and any(_similar(col, s) for s in ss):
                        continue
                    if lv and any(_similar(lv, s) for s in ss):
                        continue
                    if ex and any(_similar(ex, s) for s in ss):
                        continue
                    if ex and lv and _similar(ex, lv):
                        continue
                    if any(k in par and k in day["_general"] for k in CROSS):
                        continue
                    if len(cn & card_nouns(par)) >= 2:                      # 카드 분야 문장과 명사 2개+ 겹침 금지
                        continue
                    if day["_myeon"] + len(MYEON.findall(par)) > MYEON_MAX:   # "~면 됩니다" 하루 예산
                        continue
                    lead_line = _conflict_line(day, dom, g)
                    if lead_line:
                        seq = _drop_echo(dom, lead_line, seq)
                        par = " ".join(seq)
                        if ending(lead_line) == ending(seq[0]):
                            lead_line = _haeyo(lead_line)
                        if ending(lead_line) == ending(seq[0]):
                            continue
                        par = lead_line + " " + par
                    if strict and (_twice(par) or _pairs(par) & _pairs(day["_general"])):
                        continue
                    day["_myeon"] += len(MYEON.findall(" ".join(seq)))
                    uses = [(USE_ELEMENT, f"para:{dom}:{pool_key}", pi)]
                    if ex:
                        uses.append((USE_ELEMENT, f"extra:{dom}:{g}", ei))
                    return par, dict(p=pi, love=lv, extra=ex, color=col), uses
    raise RuntimeError(f"{dom} 조립 실패")


def _conflict_line(day: dict, dom: str, g: str) -> str | None:
    """11/10 (가): 등급과 반대로 가는 분야는 걸린 이유를 앞세운다. 좋은 날의 주의 → "하루 전체로는 좋아도 …",
    나쁜 날의 좋음 → "하루가 무거워도 …"."""
    grade = day["grade"]
    if g == "주의" and grade in GOOD:
        head, key = "하루 전체로는 좋아도", "bad"
    elif g == "좋음" and grade in ("주의", "나쁨"):
        head, key = "하루가 무거워도", "good"
    else:
        return None
    reasons = ((day.get("reasons") or {}).get(dom) or {}).get(key) or []
    for r in reasons:
        c = B.REASON_CLAUSE.get(r)
        if isinstance(c, dict):
            c = c.get(dom)
        if not c and dom == "일" and key == "good":
            c = B.REASON_CLAUSE_WORK_GOOD
        if c:
            return f"{head} {c}."
    return None


_HAEYO = (("쉬워요", "쉬워요"), ("해야 해요", "해야 해요"), ("있어요", "있어요"), ("편이에요", "편이에요"),
          ("돼요", "돼요"), ("맞아요", "맞아요"), ("보태져요", "보태져요"), ("움직여요", "움직여요"),
          ("들어와요", "들어와요"), ("따뜻해요", "따뜻해요"), ("생겨요", "생겨요"),
          ("뻐근해요", "뻐근해요"), ("지쳐요", "지쳐요"), ("빨라요", "빨라요"),
          ("돼요", "돼요"), ("해요", "해요"))


def _haeyo(line: str) -> str:
    """이유 문장을 해요체로(바로 뒤 문장과 말끝이 겹칠 때)."""
    for a, b in _HAEYO:
        if line.endswith(a + "."):
            return line[: -len(a) - 1] + b + "."
    return line


def _check(title: str, general: str, sections: list[dict], closing: str | None, grade: str) -> None:
    body = " ".join([general] + [s["text"] for s in sections] + ([closing] if closing else []))
    flat = title + " " + body
    assert flat.count("기운") <= 1, "기운 2회+"
    assert len(GYEOL.findall(flat)) <= 2, "쪽/결 3회+"
    assert n_day(body) <= 6, "본문 '~날' 말끝 7회+"
    assert not BAN.search(body), "금지 어휘 " + str(BAN.findall(body))
    assert flat.count("법이죠") <= 1, "법이죠 2회+"
    assert len(MYEON.findall(body)) <= MYEON_MAX, "'~면 돼요' 4회+"
    if grade in GOOD:
        hit = [w for w in B.LUKEWARM if w in flat]
        assert not hit, f"좋음 등급에 미지근 관용구 {hit}"


def build_story(core: MyeongriCoreResult, evaluation: dict, rx: dict, account_key: str, d: date,
                gender: str | None, recent=()) -> dict:
    """하루치 이야기. rx 는 daily_rx.select_for_day 의 (부분) 결과(evidence_text·domain_note), recent 는 30일 이력.

    돌려주는 것: title · overall · sections[{key,title,text}] · closing(None 가능) · tiers · picks · uses(이력용) · version.
    account_key 는 이력 복원의 열쇠로만 쓰인다(문장 선택은 이력과 날짜로 정해진다).
    """
    recent = list(recent)
    day = derive(core, evaluation, rx, d, gender)
    general, li, ginfo, uses = _build_general(day, recent)
    title = TITLES[day["evidence"]][li]["text"]
    scene = LEADS[day["evidence"]][li]["scene"]
    day["_body_mentioned"] = bool(ginfo["body"]) or ("몸" in scene) or ("지치" in scene) or ("피곤" in scene)
    rest = " ".join(sents(general)[1:])
    lean = day.get("lean") or {}
    if PEOPLE_POS.search(rest) and day["domains"].get("애정·관계") == "보통" and not lean.get("애정·관계"):
        lean["애정·관계"] = "위"            # 총운이 사람 운을 좋게 말한 날, 애정 문단이 "특별한 신호 없음"으로 따로 놀지 않게
        day["lean"] = lean
    links: dict[str, int] = {}
    general = _thin_links(general, links)
    day["_general"] = general
    day["_myeon"] = len(MYEON.findall(general))
    sections, picks = [], {"general": dict(title=title, **ginfo)}
    for key, dom in SECTION_ORDER:
        text, info, u = _build_domain(day, dom, recent)
        text = _thin_links(text, links)
        sections.append({"key": key, "title": dom, "text": text})
        picks[dom] = info
        uses.extend(u)
    closing = None
    if day["grade"] != "보통":
        body_so_far = general + " " + " ".join(s["text"] for s in sections)
        closes = B.CLOSE[day["grade"]]
        told = _pairs(general)
        for ci in sorted(_order(len(closes), recent, f"close:{day['grade']}"), key=lambda i: bool(_pairs(closes[i]) & told)):
            c = closes[ci]
            if "법이죠" in c and "법이죠" in body_so_far:
                continue
            if day["_myeon"] + len(MYEON.findall(c)) > MYEON_MAX:
                continue
            if any(rx.search(c) and (day["domains"].get(dm) == "주의" or (day["domains"].get(dm) == "보통" and (day.get("lean") or {}).get(dm) == "아래"))
                   for dm, rx in CLOSE_DOMAIN.items()):
                continue                         # 맺음 "오늘은 일이 순조로우니"와 일 문단 "더디게"가 함께 나오지 않게
            closing = c
            uses.append((USE_ELEMENT, f"close:{day['grade']}", ci))
            break
    _check(title, general, sections, closing, day["grade"])
    return {
        "title": title, "overall": general, "sections": sections, "closing": closing,
        "grade": day["grade"], "tiers": day["domains"], "standout": list(day["standout"]), "love": day["love"],
        "evidence_key": day["evidence"], "god": day["god"], "picks": picks, "uses": uses,
        "version": STORY_VERSION,
    }


def story_payload(base: dict | None, story: dict) -> dict:
    """build_story 결과를 화면(index.html renderTodayStory)이 읽는 story 꼴로 합친다. 예전 키(headline·body·sections[].body)는 유지."""
    out = dict(base or {})
    out.update(
        headline=story["title"], title=story["title"],
        body=story["overall"], overall=story["overall"],
        # 11/9 정오님: 제목과 총운 첫 문장이 같은 말이다. 자세히 창은 제목을 머리에 두고 본문은 둘째 문장부터 보인다
        body_rest=" ".join(sents(story["overall"])[1:]) or story["overall"],
        char_count=len(story["overall"]), sentence_count=len(sents(story["overall"])),
        sections=[{"key": s["key"], "title": s["title"], "body": s["text"], "text": s["text"]} for s in story["sections"]],
        closing=story["closing"], tiers=story["tiers"], standout=story["standout"],
        story_version=story["version"], section_version=story["version"],
    )
    return out
