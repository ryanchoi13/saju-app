"""부모·형제운 테마 (2026-12-28). 무료 2칸 + 유료 6칸, 다른 테마운과 같은 390복채·같은 잠금 원칙.

판정 기준
- 자리: 월주 = 부모·형제 자리, 일지 = 배우자 자리(궁위).
- 별: 아버지 = 편재(없으면 정재), 어머니 = 정인(없으면 편인) — 『연해자평』 방식. 부모를 모두 인성으로 보는
  『적천수』 방식도 있어 근거 상자에 밝힌다. 형제 = 비견·겁재.
- 도움이 되는가 = 그 오행이 element_tiers 의 좋음/무난/피함 중 어디인가(행운 색·점수 카드와 같은 기준).
- 세는 법·지지 관계는 theme_core 를 그대로 쓴다.
잠금: is_unlocked 는 `is True` 일 때만 유료 칸을 만들고, 잠긴 상태에서는 유료 본문을 싣지도 계산하지도 않는다.
"""
from __future__ import annotations

from html import escape

from app.engine.constants import GAN_WUXING
from app.engine.core.models import MyeongriCoreResult
from app.engine.services import family_sections as sec
from app.engine.services import theme_core as tc
from app.engine.services.business_timing import today_of
from app.engine.services.element_balance import element_tiers
from app.engine.services.theme_voice import with_hashtags
from app.engine.services.work_type import work_type

FAMILY_NARRATIVE_VERSION = "family-v1"

GROUPS = {
    "peers": ("peer", "rob_wealth"), "output": ("eating_god", "hurting_officer"),
    "wealth": ("indirect_wealth", "direct_wealth"), "officer": ("direct_officer", "seven_killings"),
    "resource": ("direct_resource", "indirect_resource"),
}
GROUP_OF = {g: k for k, gods in GROUPS.items() for g in gods}
_RANK = {"avoid": 0, "ok": 1, "good": 2}
_BOX = "border:1px solid #E2E8F0;border-radius:12px;padding:12px 14px;background:#FFFFFF;"


def _group_element(dm: str, group: str) -> str:
    return next(GAN_WUXING[s] for s in tc.STEMS if GROUP_OF[tc.god(dm, s)] == group)


def seat_state(stem_tier: str, branch_tier: str) -> str:
    """부모 자리(월주)가 내게 주는 것. 지지를 중심으로 보고 천간이 반대면 '섞임'."""
    if branch_tier == "avoid" and stem_tier != "good":
        return "burden"
    if branch_tier == "good" and stem_tier != "avoid":
        return "help"
    return "mixed"


def branch_link(a: str, b: str) -> str:
    if tc.CLASH[a] == b or (a != b and tc.punishes(a, b)):
        return "clash"
    if tc.SIX[a] == b or (a != b and any({a, b} <= t for t in tc.TRIAD)):
        return "bind"
    return "free"


def _star_state(n: int, hidden: int, tier: str, pressed: bool) -> str:
    if n == 0:
        return "hidden" if hidden else "none"
    if pressed:
        return "pressed"
    if n >= 3:
        return "strong"
    return {"avoid": "burden", "ok": "plain", "good": "good"}[tier]


def pattern_keys(a: dict) -> list[str]:
    """되풀이되는 일 3가지. 위에서부터 걸리는 것을 고르고, 모자라면 누구에게나 있는 일로 채운다."""
    n = a["n"]
    cond = (
        ("meddle", a["seat"] == "burden"),
        ("rival", a["month_groups"] == ("peers", "peers") or n["peers"] >= 3),
        ("clash", a["link"] == "clash"),
        ("money", a["rob_heavy"] and n["wealth"] >= 1),
        ("carry", a["strength"] == "weak" and n["wealth"] + n["officer"] >= 3),
        ("words", "hurting_officer" in a["front_gods"] or n["output"] >= 3),
        ("expect", "officer" in a["month_groups"]),
        ("cling", n["resource"] >= 3),
        ("silent", n["resource"] == 0),
    )
    keys = [k for k, hit in cond if hit][:3]
    # 관성(정해진 역할)이 있으면 "늘 하던 역할"을, 없으면 "말 안 해도 알 거라"를 먼저
    fill = sec.PATTERN_FILL if n["officer"] else sec.PATTERN_FILL[::-1]
    for k in (sec.PATTERN_BY_HOME[a["month_groups"][1]], *fill):
        if len(keys) < 3 and k not in keys:
            keys.append(k)
    return keys


def analyse(core: MyeongriCoreResult) -> dict:
    p = core.natal_facts.pillars
    dm = p["day"].stem
    tiers = element_tiers(core)["tiers"]
    counts = tc.natal_counts(core)
    n = {k: sum(len(counts.get(g, [])) for g in gods) for k, gods in GROUPS.items()}
    hid = tc.hidden_tally(core)
    hidden = {k: sum(hid.get(g, 0) for g in gods) for k, gods in GROUPS.items()}
    tier = {k: tiers[_group_element(dm, k)] for k in GROUPS}
    m_stem, m_main, d_main = p["month"].stem, tc.main_qi(p["month"].branch), tc.main_qi(p["day"].branch)
    seat = seat_state(tiers[GAN_WUXING[m_stem]], tiers[GAN_WUXING[m_main]])
    palace = tiers[GAN_WUXING[d_main]]
    rob_heavy = tc.rob_heavy(counts)
    a = dict(
        n=n, hidden=hidden, tier=tier, seat=seat, palace=palace, rob_heavy=rob_heavy,
        strength=work_type(core)["strength"], link=branch_link(p["month"].branch, p["day"].branch),
        month_groups=(GROUP_OF[tc.god(dm, m_stem)], GROUP_OF[tc.god(dm, m_main)]),
        front_gods={tc.god(dm, p["year"].stem), tc.god(dm, tc.main_qi(p["year"].branch)), tc.god(dm, m_stem), tc.god(dm, m_main)},
    )
    a["father"] = _star_state(n["wealth"], hidden["wealth"], tier["wealth"], rob_heavy or n["peers"] >= 3)
    a["mother"] = _star_state(n["resource"], hidden["resource"], tier["resource"], n["wealth"] >= 3)
    if n["peers"] == 0:
        a["siblings"] = "none"
    elif tier["peers"] == "good":
        a["siblings"] = "ally"
    elif n["peers"] == 1 and not rob_heavy:
        a["siblings"] = "some"
    elif tier["peers"] == "avoid":
        a["siblings"] = "rival"
    else:
        a["siblings"] = "many"
    seat_rank = {"burden": 0, "mixed": 1, "help": 2}[seat]
    if _RANK[palace] > seat_rank:
        a["own_home"] = "ease"
    elif _RANK[palace] < seat_rank:
        a["own_home"] = "root"
    else:
        a["own_home"] = "both" if seat == "help" else "even"
    a["business"] = "rob" if rob_heavy and n["wealth"] >= 1 else "help" if tier["peers"] == "good" and seat != "burden" else "plain"
    # 집·부동산: 어른 말의 무게는 '결정' 칸 첫 문단(부모 자리)과 어긋나지 않게 한다
    house = tier["resource"]
    a["house"] = "ok" if (seat == "burden" and house == "good") or (seat == "help" and house == "avoid") else house
    a["patterns"] = pattern_keys(a)
    return a


def family_years(core: MyeongriCoreResult) -> list[dict]:
    """앞으로 10년 중 세운 지지가 월지와 충(움직임)·형(마찰)·육합(가까워짐)인 해. 4분기에 보면 다음 해부터."""
    today = today_of(core)
    first = today.year + (1 if today.month >= 10 else 0)
    month = core.natal_facts.pillars["month"].branch
    out = []
    for y in range(first, first + 10):
        gz = tc.year_gz(y)
        b = gz[1]
        kind = ("move" if tc.CLASH[month] == b else "warm" if tc.SIX[month] == b
                else "friction" if tc.punishes(month, b) else None)
        if kind:
            out.append(dict(year=y, ganji=gz, kind=kind))
    return out


def _p(text: str) -> str:
    return f"<p>{escape(text)}</p>" if text else ""


def _sec(key: str, body: str, paywall: str = "unlocked") -> str:
    return f'<section data-family-section="{key}" data-paywall="{paywall}"><h2>{escape(sec.TITLES[key])}</h2>{body}</section>'


def _titled(entry: tuple[str, ...], name: str) -> str:
    return f"<h3>{escape(entry[0])}</h3>" + "".join(_p(t.format(name=name)) for t in entry[1:])


def _paid(core: MyeongriCoreResult, name: str, a: dict) -> tuple[str, dict]:
    rows = (("marriage", sec.MARRIAGE[a["link"]]), ("house", sec.HOUSE[a["house"]]), ("business", sec.BUSINESS[a["business"]]))
    decisions = (_titled(sec.DECISION[a["seat"]], name) + '<div style="display:grid;gap:8px;">'
                 + "".join(f'<div data-family-decision="{k}" style="{_BOX}"><strong>{sec.DECISION_LABEL[k]}</strong>'
                           f'<p style="margin:4px 0 0;">{escape(t.format(name=name))}</p></div>' for k, t in rows)
                 + "</div>" + _p(sec.DECISION_HABIT[a["seat"]]))
    years = family_years(core)
    lines = {"move": sec.YEAR_MOVE, "friction": sec.YEAR_FRICTION, "warm": sec.YEAR_WARM}
    seen: dict[str, int] = {}
    items = []
    for r in years:
        i = seen.get(r["kind"], 0)
        seen[r["kind"]] = i + 1
        items.append(f'<li data-family-year="{r["year"]}"><strong>{r["year"]}년 · {sec.YEAR_LABEL[r["kind"]]}</strong> '
                     f'{escape(lines[r["kind"]][min(i, 1)])}</li>')
    actions = [sec.ACTIONS[a["seat"]]]
    if a["business"] == "rob":
        actions.append(sec.ACTIONS["rob"])
    actions.append(sec.ACTIONS["distance" if a["link"] == "clash" or a["seat"] == "burden" else "contact"])
    timing = (_p(sec.TIMING_LEAD) + '<ul style="padding-left:18px;display:grid;gap:6px;">' + "".join(items) + "</ul>"
              + f"<h3>{escape(sec.ACTION_HEADING)}</h3><ol>"
              + "".join(f'<li data-family-action="{i}">{escape(t)}</li>' for i, t in enumerate(actions, 1)) + "</ol>")
    html = "".join((
        _sec("father", _titled(sec.FATHER[a["father"]], name) + _p(sec.ELDER_NOTE)),
        _sec("mother", _titled(sec.MOTHER[a["mother"]], name)),
        _sec("siblings", _titled(sec.SIBLINGS[a["siblings"]], name) + _p(sec.SIBLING_NOTE)),
        _sec("decisions", decisions),
        _sec("own_home", _titled(sec.OWN_HOME[a["own_home"]], name) + _p(sec.OWN_HOME_LINK[a["link"]])),
        _sec("timing", timing),
    ))
    return html, dict(years=years)


def build_family_report(core: MyeongriCoreResult, user_name: str, *, is_unlocked: bool = False) -> dict:
    unlocked = is_unlocked is True
    name = user_name or "회원"
    a = analyse(core)
    home = _titled(sec.HOME[a["month_groups"][1]], name) + _p(sec.SEAT[a["seat"]].format(name=name))
    patterns = '<div style="display:grid;gap:8px;">' + "".join(
        f'<div data-family-pattern="{k}" style="{_BOX}"><strong>{escape(t)}</strong>'
        f'<p style="margin:4px 0 0;">{escape(x.format(name=name))}</p><p style="margin:4px 0 0;">{escape(f)}</p></div>'
        for k, (t, x, f) in ((k, sec.PATTERNS[k]) for k in a["patterns"])) + "</div>"
    free = _sec("home", home, "free") + _sec("patterns", patterns, "free")
    summary = {k: a[k] for k in ("n", "tier", "seat", "palace", "link", "father", "mother", "siblings", "own_home", "business", "house", "patterns")}
    if unlocked:
        gated, ev = _paid(core, name, a)
        gated = '<hr data-paywall-boundary="family" style="border:0;border-top:1px dashed #94A3B8;margin:18px 0;">' + gated
        summary.update(ev)
    else:
        toc = "".join(f'<li data-family-locked="{k}"><span class="locked-num">{i:02d}</span> {escape(t)}</li>'
                      for i, (k, t) in enumerate(sec.LOCKED_SECTIONS, 3))
        gated = ('<section data-paywall="locked" data-locked="true"><h2>이어지는 풀이</h2>'
                 f'<p>{escape(sec.LOCKED_TEASER)}</p><ul data-locked-toc style="list-style:none;padding-left:0;">{toc}</ul></section>'
                 f'<a href="#paywall-theme-family" data-paywall-cta="theme-family">{escape(sec.CTA)}</a>')
    n = a["n"]
    evidence = ('<details class="reading-evidence"><summary>이 풀이의 근거 · 명리 용어 포함</summary><h4>가족을 읽는 법</h4>'
                f'<p>원국 여덟 글자(천간 3 + 지지 본기 4) 기준 재성 {n["wealth"]}곳, 인성 {n["resource"]}곳, 비겁 {n["peers"]}곳, '
                f'관성 {n["officer"]}곳, 식상 {n["output"]}곳.</p>'
                '<p>월주를 부모·형제 자리로, 일지를 배우자 자리로 보았어요. 아버지는 편재, 어머니는 정인, 형제는 비견·겁재로 읽는 『연해자평』 방식을 따랐어요. '
                '『적천수』처럼 부모를 모두 인성으로 보는 방식도 있어요. 도움이 되는지는 행운 색과 같은 3단계 기준(좋음·무난·피함)으로 판정했어요.</p></details>')
    content = (f'<div class="theme-reading" data-theme="family" data-narrative-version="{FAMILY_NARRATIVE_VERSION}" '
               f'data-unlocked="{str(unlocked).lower()}">' + free + gated + evidence
               + f'<p class="reading-caption">{escape(sec.DISCLAIMER)}</p></div>')
    return {"title": f"{escape(name)}님 정통 명리 부모·형제운", "content": with_hashtags(content, core),
            "narrative_version": FAMILY_NARRATIVE_VERSION, "is_unlocked": unlocked, "evidence_summary": summary}
