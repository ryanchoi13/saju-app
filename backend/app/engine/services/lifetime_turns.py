"""평생운세 6 '앞으로 운이 바뀌는 때' (2026-12-24 정오님 승인).

- 다음 대운이 시작되는 해를 크게 보여 주고, 앞으로 몇 해 가운데 눈여겨볼 해를 최대 3개 짚는다.
- 조심할 해와 풀리기 쉬운 해를 같은 점수 기준(3점 이상)으로 고른다. 한쪽이 없으면 만들어 내지 않는다.
- 사건을 단정하지 않고(…하기 쉬워요), 달은 짚지 않는다. 명리의 해석이지 검증된 예측이 아니다.
"""

from __future__ import annotations

from app.engine.constants import GAN_WUXING, ZHI_WUXING
from app.engine.services import daily_score
from app.engine.services import lifetime_flow as flow

THRESHOLD = 3        # 조심할 해·풀리기 쉬운 해 모두 이 점수부터
LIMIT = 3
MIN_SPAN = 5         # 대운이 곧 바뀌는 사람도 적어도 앞으로 5년은 본다

_FAV = {"strong": {"output", "wealth", "officer"}, "weak": {"peer", "resource"}}
_WATCH_ORDER = ("stem_clash", "clash:day", "clash:month", "triple_punish", "clash:year", "clash:hour")

WATCH = {
    "stem_clash": ("바깥의 기준과 내 방식이 부딪히기 쉬워요.", "맞서서 이기려 들면 힘이 많이 들어요.",
                   "그러니 지킬 것과 양보할 것을 미리 나눠 두세요."),
    "clash:day": ("사는 곳이나 가까운 관계가 움직이기 쉬워요.", "집이나 사람에 관한 결정은 서두를수록 아쉬움이 남아요.",
                  "그러니 알아볼 시간을 넉넉히 잡아 두세요."),
    "clash:month": ("하던 일이나 맡은 자리가 움직이기 쉬워요.", "바꾸고 싶은 마음이 급하게 올라올 수도 있고요.",
                    "그럴 땐 다음 자리를 정해 둔 뒤에 움직이면 덜 흔들려요."),
    "triple_punish": ("얽혀 있던 일을 정리하게 되기 쉬워요.", "미뤄 둔 문제가 한꺼번에 눈에 들어올 수도 있고요.",
                      "그럴 땐 급한 것부터 하나씩 풀면 마음이 놓여요."),
    "clash:year": ("집안이나 오래된 인연 쪽에 마음 쓸 일이 늘기 쉬워요.", "혼자 떠안으면 금세 지쳐요.",
                   "그러니 식구끼리 할 일을 먼저 나눠 보세요."),
    "clash:hour": ("세워 둔 계획이 바뀌기 쉬워요.", "한 가지 길만 보고 있으면 당황하게 돼요.",
                   "그러니 두 번째 계획도 함께 준비해 보세요."),
}
WATCH_YOUNG = {      # 19세까지 — 집·학교·친구 이야기로만
    "stem_clash": ("어른들의 기준과 내 생각이 부딪히기 쉬워요.", "참기만 하면 서운함이 쌓여요.",
                   "그러니 하고 싶은 말을 차분한 때에 꺼내 보세요."),
    "clash:day": ("사는 곳이나 가까운 친구가 바뀌기 쉬워요.", "낯선 자리에 익숙해지는 데는 시간이 걸려요.",
                  "그러니 마음 편한 사람 한 명과는 자주 이야기해 보세요."),
    "clash:month": ("다니는 곳이나 하던 공부가 바뀌기 쉬워요.", "새 방식이 손에 붙기 전에는 답답할 수도 있고요.",
                    "그럴 땐 잘하던 것 하나를 그대로 이어 가면 덜 흔들려요."),
    "triple_punish": ("오래 이어 온 관계를 다시 보게 되기 쉬워요.", "작은 오해가 겹칠 수도 있고요.",
                      "그럴 땐 하나씩 물어보면 마음이 놓여요."),
    "clash:year": ("집안 분위기가 달라지기 쉬워요.", "혼자 짐작하면 걱정이 커져요.",
                   "그러니 궁금한 것은 어른에게 바로 물어보세요."),
    "clash:hour": ("하고 싶던 일의 순서가 바뀌기 쉬워요.", "한 가지만 보고 있으면 속상해져요.",
                   "그러니 해 보고 싶은 것을 두 가지쯤 적어 보세요."),
}
GOOD_FAVOR = {
    "peer": ("뜻을 같이할 사람이 곁에 모이기 쉬워요.", "혼자 들던 짐도 한결 가벼워지고요.",
             "미뤄 둔 일이 있다면 함께할 사람을 찾아보세요."),
    "output": ("솜씨와 생각을 밖으로 꺼내기 쉬워요.", "해 온 것을 보여 줄수록 알아보는 사람이 늘고요.",
               "작은 것부터 하나 내놓아 보세요."),
    "wealth": ("애쓴 만큼 손에 남기 쉬워요.", "들고 나는 돈의 흐름도 전보다 또렷해지고요.",
               "모아 둘 돈을 먼저 떼어 두면 오래 든든해요."),
    "officer": ("맡은 일에서 인정받기 쉬워요.", "책임이 늘어도 감당할 힘이 함께 붙고요.",
                "해 보고 싶던 역할이 있다면 먼저 손을 들어 보세요."),
    "resource": ("배움과 도움이 들어오기 쉬워요.", "어려울 때 기댈 사람도 곁에 생기고요.",
                 "미뤄 둔 공부가 있다면 이때 시작해 보세요."),
}
GOOD_FAVOR_YOUNG = {
    "peer": ("마음 맞는 친구를 만나기 쉬워요.", "함께하면 어려운 일도 재미있어지고요.", "같이 해 보고 싶은 것을 먼저 말해 보세요."),
    "output": ("재주를 보여 주기 쉬워요.", "만들고 말하는 일에도 자신이 붙고요.", "좋아하는 것 하나를 끝까지 만들어 보세요."),
    "wealth": ("노력한 만큼 결과가 보이기 쉬워요.", "스스로 계획하는 힘도 자라고요.", "작은 목표를 하나 정해 보세요."),
    "officer": ("맡은 일을 잘 해내기 쉬워요.", "믿고 맡기는 어른도 늘고요.", "해 보고 싶던 역할에 손을 들어 보세요."),
    "resource": ("배우는 것이 머리에 잘 들어오기 쉬워요.", "도와주는 어른도 곁에 생기고요.", "궁금하던 것 하나를 깊이 배워 보세요."),
}
GOOD_FILL = {        # 타고난 사주에 없던 기운이 들어오는 해
    "木": ("새로 시작할 마음이 생기기 쉬워요.", "평소에 약하던 첫걸음이 가벼워지고요.", "미뤄 둔 일을 작게라도 시작해 보세요."),
    "火": ("마음을 밖으로 꺼내기 쉬워요.", "평소에 삼키던 말도 한결 편하게 나오고요.", "고마운 사람에게 먼저 표현해 보세요."),
    "土": ("한자리를 지키는 힘이 붙기 쉬워요.", "들떠 있던 생활도 차츰 자리를 잡고요.", "오래 이어 갈 습관을 하나 정해 보세요."),
    "金": ("맺고 끊는 힘이 붙기 쉬워요.", "미뤄 둔 정리도 전보다 수월해지고요.", "끝내야 할 일 하나를 골라 매듭지어 보세요."),
    "水": ("쉬면서 생각을 모으기 쉬워요.", "바쁘게만 지내던 마음에도 여유가 생기고요.", "혼자 돌아보는 시간을 따로 잡아 보세요."),
}
GOOD_BOND = {
    "bond:day": ("가까운 사람과 마음이 맞기 쉬워요.", "집안 분위기도 한결 부드러워지고요.", "함께 정할 일이 있다면 이때 꺼내 보세요."),
    "bond:month": ("일과 사람이 한 방향으로 모이기 쉬워요.", "손발이 맞아 같은 힘으로 더 멀리 가고요.", "함께할 계획이 있다면 이때 맞춰 보세요."),
    "triple": ("흩어져 있던 힘이 한데 모이기 쉬워요.", "하나에 몰두할수록 속도가 붙고요.", "이것저것보다 하나를 골라 밀어 보세요."),
}

FOCUS = {"비겁": "내 힘과 곁의 사람", "식상": "해 보고 표현하는 일", "재성": "돈과 살림",
         "관성": "책임과 맡은 자리", "인성": "배움과 쉼"}
PREPARE = {
    "비겁": "그 전에 혼자 할 일과 함께할 일을 나눠 두면 한결 수월해요.",
    "식상": "그 전에 해 보고 싶은 일을 작게 시험해 두면 시작이 가벼워요.",
    "재성": "그 전에 들고 나는 돈을 한눈에 볼 수 있게 정리해 두면 든든해요.",
    "관성": "그 전에 맡을 일과 맡지 않을 일의 선을 그어 두면 덜 무거워요.",
    "인성": "그 전에 배우고 싶은 것과 쉬는 방식을 정해 두면 마음이 편해요.",
}


def _direction(profile) -> str | None:
    state = str(profile.get("strength") or "")
    return "strong" if state in daily_score.YONG_STRONG else "weak" if state in daily_score.YONG_WEAK else None


def rate_year(year: int, cycle_branch: str | None, natal: dict[str, str], day_stem: str, profile: dict) -> dict:
    """한 해의 조심 점수와 도움 점수, 가장 큰 이유.

    조심: 일간 충 3 · 일지/월지 충 3 · 년지/시지 충 2(대운도 같은 자리를 치면 +1) · 삼형 완성 3
    도움: 없던 기운 채움 3 · 필요한 기운이 천간과 지지에 함께 3(하나만 1) · 일지/월지 육합 2 · 삼합 완성 2
          억부가 보류면 '필요한 기운'은 세지 않는다. 이미 많은 기운과 억부에 짐이 되는 기운은 도움으로 치지 않는다.
    """
    stem, branch = flow.year_pillar(year)
    relations = flow._branch_relations(branch, natal)
    cycle_hits = {p for k, p in flow._branch_relations(cycle_branch, natal) if k == "clash"} if cycle_branch else set()
    extra = [branch] + ([cycle_branch] if cycle_branch else [])

    watch, w = {}, 0
    if frozenset((stem, day_stem)) in flow.STEM_CLASH:
        watch["stem_clash"] = 3
    for kind, pos in relations:
        if kind == "clash":
            watch[f"clash:{pos}"] = (3 if pos in ("day", "month") else 2) + (pos in cycle_hits)
    if flow._completes_punish(extra, natal):
        watch["triple_punish"] = 3
    w = sum(watch.values())

    direction = _direction(profile)
    els = profile["elements"]

    def helps(element):
        """True 도움 · False 짐 · None 판단 보류"""
        if els[element]["state"] == "many":
            return False
        return None if direction is None else daily_score._god_group(day_stem, element) in _FAV[direction]

    pair = (GAN_WUXING[stem], ZHI_WUXING[branch])
    good = {}
    fills = [e for e in dict.fromkeys(pair) if els[e]["state"] == "none" and helps(e) is not False]
    if fills:
        good[f"fill:{fills[0]}"] = 3
    favor = [helps(e) is True for e in pair]
    if any(favor):
        good[f"favor:{daily_score._god_group(day_stem, pair[0 if favor[0] else 1])}"] = 3 if all(favor) else 1
    for kind, pos in relations:
        if kind == "six" and pos in ("day", "month"):
            good[f"bond:{pos}"] = 2
    triples = [e for e in flow._completes_triple(extra, natal) if helps(e) is not False]
    if triples:
        good["triple"] = 2
    g = sum(good.values())

    out = {"year": year, "ganji": stem + branch, "watch": w, "good": g, "watch_why": watch, "good_why": good,
           "tone": None, "reason": None, "score": 0}
    if w >= THRESHOLD:
        reason = max(watch, key=lambda k: (watch[k], -_WATCH_ORDER.index(k)))
        out.update(tone="watch", reason=reason, score=w)
    elif g >= THRESHOLD and w == 0:            # 걸리는 것이 하나라도 있으면 '풀리기 쉬운 해'라고 하지 않는다
        out.update(tone="good", reason=max(good, key=good.get), score=g)
    return out


def pick_years(this_year: int, now: dict | None, nxt: dict, natal, day_stem, profile) -> list[dict]:
    """내년부터 다음 대운 전해까지(적어도 5년) 눈여겨볼 해 최대 3개, 연도순.

    조심할 해와 풀리기 쉬운 해가 모두 있으면 하나씩은 꼭 넣는다. 이유가 같은 해는 한 번만 쓴다.
    """
    turn = nxt["start_year"]
    branch_of = lambda c: ((c or {}).get("pillar") or {}).get("branch")
    found = [rate_year(y, branch_of(nxt if y >= turn else now), natal, day_stem, profile)
             for y in range(this_year + 1, max(turn - 1, this_year + MIN_SPAN) + 1) if y != turn]
    found = sorted((r for r in found if r["tone"]), key=lambda r: (-r["score"], r["year"]))
    picks = [next((r for r in found if r["tone"] == tone), None) for tone in ("watch", "good")]
    picks = [r for r in picks if r]
    for r in found:
        if len(picks) >= LIMIT:
            break
        if r["reason"] not in {p["reason"] for p in picks}:
            picks.append(r)
    return sorted(picks, key=lambda r: r["year"])


def lines_for(row: dict, age: int) -> tuple[str, str, str]:
    kind, _, key = row["reason"].partition(":")
    if row["tone"] == "watch":
        return (WATCH_YOUNG if age <= 19 else WATCH)[row["reason"]]
    if kind == "favor":
        return (GOOD_FAVOR_YOUNG if age <= 19 else GOOD_FAVOR)[key]
    return GOOD_FILL[key] if kind == "fill" else GOOD_BOND[row["reason"]]


_WHY_KO = {"stem_clash": "일간 천간충", "clash:day": "일지 충", "clash:month": "월지 충", "clash:year": "년지 충",
           "clash:hour": "시지 충", "triple_punish": "삼형 완성", "bond:day": "일지 육합", "bond:month": "월지 육합",
           "triple": "삼합 완성"}


def why_for(row: dict) -> str:
    parts = []
    for key, weight in row[f"{row['tone']}_why"].items():
        if key.startswith("fill:"):
            parts.append(f"원국에 없던 {key[5:]} 채움")
        elif key.startswith("favor:"):
            parts.append("필요한 기운이 천간과 지지에 함께" if weight == 3 else "필요한 기운 하나")
        else:
            parts.append(_WHY_KO[key])
    return f"{row['year']}년 {row['ganji']} · " + " · ".join(parts) + "."
