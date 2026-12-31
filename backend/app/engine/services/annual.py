"""Evidence-backed annual reader (v2): 중심 주제를 앞세운 구성.

계산·근거(timing, select_overall_domains)는 그대로 두고, 사용자에게 보이는 글만
annual_v2 문구 은행에서 고른다. 접고 펼치는 요소는 쓰지 않는다.

- 올해: 총운 → 올해의 세 가지 → 분야 5칸(엔진이 짚은 중심 분야가 맨 위)
- 월별: 한 단어 + 두 문장(사건이 아니라 태도)
- 금기어: 문구 은행은 처음부터 금기어 없이 쓰였고, annual_v2.validate_year 와
  테스트가 전수 검사한다. 같은 사람·같은 해에는 항상 같은 글이 나온다.
"""
from __future__ import annotations

import logging
import re
from datetime import date
from html import escape

from app.engine.core.models import MyeongriCoreResult
from app.engine.timing import calculate_timing
from app.engine.calendar import to_solar
from app.engine.semantic.overall import select_overall_domains, OVERALL_VERSION
from app.engine.services.theme_voice import lift_notes, strip_notes
from app.engine.services import annual_voice
from app.engine.services.annual_editorial import NARRATIVE_VERSION
from app.engine.services.annual_copy import (
    CopyLedger, seed_from, flow_of, phrases, same_idea, split_sentences,
)
from app.engine.services import annual_v2, daily_score
from app.engine.services import annual_touch
from app.engine.services import annual_depth
from app.engine.services import annual_contract
from app.engine.services.element_balance import natal_balance

logger = logging.getLogger("dalha.annual")


# ---------------------------------------------------------------------------
# 올해 풀이
# ---------------------------------------------------------------------------
def _annual_reading(selection, core=None, timing=None, year=None):
    reading = annual_v2.compose_year(selection)
    reading["source_ids"] = sorted({s for c in selection["selected"] for s in c["source_ids"]})
    if core is not None and timing is not None:
        basis = _basis(core, timing, year, selection.get("focal_god"))
        if basis:
            reading["basis"] = basis
            _extend_areas(reading, basis["area_extra"])
        reading["extras"] = _extras(core, timing, year)
    return reading


def _extras(core, timing, year=None):
    """11/15 새 칸: 올해 힘이 되는 사람 · 올해의 신살 · 올해 개운법. 계산이 실패하면 칸 없이 간다."""
    try:
        from app.engine.services.annual_touch import GAN_WUXING, ZHI_WUXING
        p = core.natal_facts.pillars
        pillar = timing.annual.get("pillar") or {}
        ranking = natal_balance(core).get("ranking") or [None]
        supplement = ranking[0]
        months = []
        if year and supplement:
            # 보완 기운이 그달 월주(15일 기준, 월별 탭과 같은 대표일)의 천간이나 지지에 드는 달
            for m in range(1, 13):
                ganji = daily_score.calendar_ganji(date(year, m, 15))[1]
                if supplement in (GAN_WUXING.get(ganji[0]), ZHI_WUXING.get(ganji[1])):
                    # 12/13: 월별 탭에서 '주의'인 달은 뺀다. 개운법이 "이달에 미뤄 둔 일을 시작하세요"라고 하는데
                    # 같은 달 월별 운세가 주의라고 하면 한 풀이 안에서 서로 반대로 말하게 된다(샘플 100명 중 73명).
                    if ((_month_grade(core, date(year, m, 15)) or {}).get("key")) == "caution":
                        continue
                    months.append(m)
        return annual_depth.compose_extras(
            supplement=supplement, day_element=GAN_WUXING.get(p["day"].stem),
            year_branch=pillar.get("branch"), day_branch=p["day"].branch,
            avoid=ranking[-1] if len(ranking) > 1 else None, supplement_months=months)
    except Exception:
        logger.warning("올해 새 칸 계산 실패", exc_info=True)
        return []


def _contract_months(core, birth_date, year):
    """12/29 부동산·큰 계약에서 짚을 달. 미성년이거나 계산이 실패하면 None(칸과 월별 문장을 모두 내지 않는다)."""
    if not annual_contract.is_adult(birth_date, year):
        return None
    try:
        days = {m: date(year, m, 15) for m in range(1, 13)}
        return annual_contract.contract_months(
            core, year, {m: _month_grade(core, d) for m, d in days.items()},
            {m: daily_score.calendar_ganji(d)[1] for m, d in days.items()})
    except Exception:
        logger.warning("부동산·큰 계약 계산 실패 year=%s", year, exc_info=True)
        return None


def _basis(core, timing, year, year_god):
    """11/8: 올해 간지 × 원국 · 보완 기운 · 대운 → 맨 아래 근거 상자 + 분야별로 더할 문장.
    계산이 실패하면 리포트는 예전 구성 그대로 낸다."""
    try:
        pillar = timing.annual.get("pillar") or {}
        stem, branch = pillar.get("stem"), pillar.get("branch")
        if not stem or not branch:
            return None
        p = core.natal_facts.pillars
        natal = {k: p[k].branch for k in ("year", "month", "day", "hour") if p.get(k)}
        return annual_touch.compose_basis(
            year=year, year_stem=stem, year_branch=branch, natal=natal, day_stem=p["day"].stem,
            balance=natal_balance(core), strength=str(core.synthesis.strength_state or ""),
            cycle=timing.luck_cycle.get("current"), year_god=year_god)
    except Exception:
        logger.warning("올해 근거 계산 실패 year=%s", year, exc_info=True)
        return None


def _month_focus_lines(months):
    """분야마다 월별 탭에서 초점이 모이는 달(최대 3개)을 한 문장으로 — 올해 탭과 월별 탭을 잇는다."""
    by_area = {}
    for m in months:
        area = (m["reading"].get("focus") or {}).get("area")
        if area:
            by_area.setdefault(area, []).append(m["month"])
    # 11/15: 초점 달이 한쪽 반기에 몰리면 '상반기에는/하반기에는' 안내까지 녹인다(따로 칸을 두지 않는다).
    return {area: annual_depth.focus_lines(area, ms) for area, ms in by_area.items()}


_YEAR_LINK = re.compile(r"^(그런데|게다가|마침) (?=올해는)")
_CYCLE_LINK = re.compile(r"^게다가 (?=10년)")


def _fit_link(s, added, before):
    """12/23 이어 주는 말은 앞 문장이 실제로 그 자리에 있을 때만 남긴다(겹쳐서 빠지면 외톨이 접속어가 된다)."""
    if _YEAR_LINK.match(s) and len(added) != 1:
        return _YEAR_LINK.sub("", s)
    if _CYCLE_LINK.match(s) and not (added and "올해는" in added[-1]):
        return _CYCLE_LINK.sub("", s)
    if _CYCLE_LINK.match(s) and added[-1].startswith("게다가"):
        return _CYCLE_LINK.sub("", s)
    if s.startswith("그러니 ") and any(x.startswith("그러니") for x in before):     # 한 칸에 '그러니'는 한 번
        return s[len("그러니 "):]
    return s


def _extend_areas(reading, extra):
    """분야마다 원국 근거·올해 관계·대운 문장을 뒤에 붙인다(일반 분야 최대 5, 중심 분야 최대 7)."""
    for area in reading["areas"]:
        cap = annual_v2.AREA_SENTENCE_MAX_CENTRAL if area["central"] else annual_v2.AREA_SENTENCE_MAX
        sentences = list(area["sentences"])
        added = area.setdefault("paragraphs", dict(lead=list(sentences), do=[], watch=[], basis=[]))["basis"]
        seen = set().union(*(phrases(x) for x in sentences)) if sentences else set()
        for s in extra.get(area["area"], ()):
            if len(sentences) >= cap:
                break
            s = _fit_link(s, added, area["paragraphs"]["lead"] + added)
            if s not in sentences and not (phrases(s) & seen):   # 12/13: 앞 문장과 같은 말이면 붙이지 않는다
                seen |= phrases(s)
                sentences.append(s)
                added.append(s)
        area["sentences"], area["text"] = sentences, " ".join(sentences)


TERM_KO = {
    "小寒": "소한", "立春": "입춘", "惊蛰": "경칩", "驚蟄": "경칩", "清明": "청명", "立夏": "입하",
    "芒种": "망종", "芒種": "망종", "小暑": "소서", "立秋": "입추", "白露": "백로", "寒露": "한로",
    "立冬": "입동", "大雪": "대설",
    "XIAO_HAN": "소한", "LI_CHUN": "입춘", "JING_ZHE": "경칩", "DA_XUE": "대설",
}


def _term_period(target):
    """대표일이 속한 절기 달의 시작(절입일)과 끝. 계산하지 못하면 None (그 한 줄만 뺀다)."""
    try:
        from datetime import timedelta
        from lunar_python import Solar
        lunar = Solar.fromYmd(target.year, target.month, target.day).getLunar()
        prev, nxt = lunar.getPrevJie(), lunar.getNextJie()
        s, e = prev.getSolar(), nxt.getSolar()
        start = date(s.getYear(), s.getMonth(), s.getDay())
        end = date(e.getYear(), e.getMonth(), e.getDay()) - timedelta(days=1)
        name = TERM_KO.get(prev.getName())
        if not name or not start <= target <= end:
            return None
        return dict(name=name, start=start, end=end)
    except Exception:  # 라이브러리 버전 차이 등. 풀이 전체를 막지 않는다.
        logger.warning("절기 기간 계산 실패 target=%s", target, exc_info=True)
        return None


def _month_focus(selection):
    """그달에 엔진이 짚은 분야(primary_domains 첫째)를 v2 분야로. 없으면 그달 십성의 분야."""
    modes = {c["domain"]: c.get("mode", "base") for c in selection.get("candidates", ())}
    primary = list(selection.get("primary_domains") or ())
    for domain in primary:
        area = annual_v2.ENGINE_TO_AREA.get(domain)
        if area:
            return area, flow_of(modes.get(domain))
    # 엔진이 짚은 분야가 다섯 분야 밖(마음·대인관계·이동 등)이면 분야는 십성으로 고르되,
    # 그달의 흐름(합·충 등)은 엔진이 짚은 첫 분야의 것을 그대로 쓴다.
    flow = flow_of(modes.get(primary[0])) if primary else "base"
    return annual_v2.GOD_AREA.get(selection.get("focal_god"), "health"), flow


def _month_grade(core, target):
    """그달 월주 × 원국을 오늘의 운세와 같은 산식으로 매겨 좋음·보통·주의로 묶는다. 실패하면 등급 없이 간다."""
    try:
        month_pillar = daily_score.calendar_ganji(target)[1]
        result = daily_score.evaluate(core, month_pillar, target)
        grade = annual_v2.month_grade(result["grade"], result["items"], target.month)
        if grade:
            grade.update(score=result["score"], pillar=month_pillar)
        return grade
    except Exception:
        logger.warning("월 등급 계산 실패 target=%s", target, exc_info=True)
        return None


def _monthly_reading(selection, ledger, month, year_god, target, grade=None):
    area, flow = _month_focus(selection)
    return annual_v2.compose_month(ledger, month, month_god=selection.get("focal_god"), year_god=year_god,
                                   focus_area=area, flow=flow, period=_term_period(target), grade=grade)


# ---------------------------------------------------------------------------
# 화면 조립 (접고 펼치는 요소 없이 모두 펼쳐서 보여준다)
# ---------------------------------------------------------------------------
def _render_basis_box(reading):
    """맨 아래 '이 풀이의 근거' 상자(11/8). 번호 매기는 h3 를 쓰지 않아 본문과 위계가 다르다."""
    items = "".join(
        f'<p data-annual-basis="{it["key"]}"><strong>{escape(it["label"])}</strong><br>'
        f'{escape(" ".join(it["sentences"]))}</p>' for it in (reading.get("basis") or {}).get("items", ()))
    return ('<section class="annual-basis" aria-label="이 풀이의 근거">'
            '<h4 class="annual-basis-title">이 풀이의 근거</h4>'
            f'{items}</section>')


def _render_area_body(area):
    """분야 글: 풀이 → 이렇게 해 보세요 → 조심할 점 → 원국·대운·초점 달. 빈 단락은 쓰지 않는다."""
    para = area.get("paragraphs")
    if not para:
        return f'<p>{escape(area["text"])}</p>'
    out = [f'<p>{escape(" ".join(para["lead"] + para["basis"]))}</p>'] if para["lead"] or para["basis"] else []
    for key, label in (("do", "이렇게 해 보세요"), ("watch", "조심할 점")):
        if para[key]:
            out.append(f'<p data-annual-tip="{key}"><strong>{label}</strong> {escape(" ".join(para[key]))}</p>')
    return "".join(out)


def _render_extras(reading):
    out = []
    for extra in reading.get("extras") or ():
        note = f'<p class="annual-extra-note">{escape(extra["note"])}</p>' if extra.get("note") else ""
        body = "".join(
            (f'<p data-annual-tip="extra"><strong>{escape(label)}</strong> ' if label else '<p>')
            + f'{escape(" ".join(ss))}</p>' for label, ss in extra.get("paragraphs") or [(None, extra["sentences"])])
        out.append(f'<section class="annual-extra" data-annual-extra="{extra["key"]}">'
                   f'<h3>{escape(extra["label"])}</h3>{note}{body}</section>')
    return "".join(out)


def _render_year(reading):
    parts = [
        '<section class="annual-overview"><h3>올해 총운 · 나에게 어떤 해일까</h3>',
        f'<p class="annual-lead">{escape(reading["title"])}</p>',
    ]
    if reading.get("image"):      # 문장 규칙 v2(11/22): 일간 그림이 올해를 만나는 한 줄 + 해시태그 셋
        parts.append(f'<p class="annual-image">{escape(reading["image"])}</p>')
    if reading.get("tags"):
        parts.append(f'<p class="annual-tags">{escape(" ".join(reading["tags"]))}</p>')
    parts += [
        f'<p>{escape(" ".join(reading["overview"]))}</p></section>',
        '<section class="annual-three"><h3>올해 꼭 기억할 세 가지</h3>',
    ]
    for item in reading["three"]:
        parts.append(f'<p data-annual-three="{item["key"]}"><strong>{escape(item["label"])}</strong><br>'
                     f'{escape(item["text"])}</p>')
    parts.append('</section>')
    for area in reading["areas"]:
        heading = ("올해의 중심 · " if area["central"] else "") + area["label"]
        parts.append(
            f'<section class="annual-domain" data-report-domain="{area["area"]}" '
            f'data-central="{str(area["central"]).lower()}" data-flow="{area["mode"]}">'
            f'<h3 data-toc-label="{escape(area["label"], quote=True)}">{escape(heading)}</h3>'
            f'{_render_area_body(area)}</section>')
    parts.append(_render_extras(reading))
    return "".join(parts)


# 12/25 정오님: 흐름 문단이 이미 '장면 + 장면 + 조언'으로 끝나는데 그 뒤에 처방 두 문장·올해 흐름 속 문단이 또 붙어
# 조언이 겹쳤다. 이유·처방은 그달에 자리·관계 신호(충·형·해·합·귀인·문창)가 있을 때만 한 문단으로 붙이고,
# 십성 흐름과 같은 말이 되는 이유(책임이 몰림 등)와 '올해 흐름 속 이번 달'은 뺀다. 분야별 한 줄 다섯은 모든 달 그대로.
MONTH_SIGNAL_KINDS = ("clash", "punish", "harm", "join", "noble", "literary")


def _month_signal(reading, seen_advice) -> str:
    g = reading.get("grade")
    if not g or g.get("key") not in ("good", "caution"):
        return ""
    if annual_v2._reason_kind(g.get("basis") or "") not in MONTH_SIGNAL_KINDS or g["advice"] in seen_advice:
        return ""
    # 처방이 그달 다른 칸(흐름·초점·분야 한 줄·할 일)과 같은 뜻이면 이유만 남긴다
    others = [s for t in (reading["flow_text"], reading["focus"]["text"]) for s in split_sentences(t)]
    others += [reading["do"], reading["avoid"], *(l["text"] for l in reading["lines"])]
    advice = g["advice"]
    if any(same_idea(s, o) for s in split_sentences(advice) for o in others):
        advice = ""
    seen_advice.add(g["advice"])
    return f'<p class="annual-month-signal">{escape((g["reason"] + " " + advice).strip())}</p>'


def _render_month_card(month, reading, seen_advice=None):
    lines = "".join(f'<li><strong>{escape(l["label"])}</strong> {escape(l["text"])}</li>' for l in reading["lines"])
    period = f'<div class="annual-month-period">{escape(reading["period"])}</div>' if reading["period"] else ""
    g = reading.get("grade")
    grade = _month_signal(reading, set() if seen_advice is None else seen_advice)
    link = ""
    return (
        f'<article data-report-month="{month}" data-flow="{reading["flow"]}" '
        + (f'data-term="{escape(reading["term"])}" ' if reading.get("term") else "") +
        f'data-grade="{g["key"] if g else ""}" class="annual-month" '
        'style="border-left:4px solid #2D6A4F">'
        f'<h4>{month}월 · {escape(reading["verdict"])}</h4>{period}'
        f'<p class="annual-month-flow">{escape(reading["flow_text"])}</p>{grade}{link}'
        f'<h5>이달의 초점 · {escape(reading["focus"]["label"])}</h5><p>{escape(reading["focus"]["text"])}</p>'
        + (f'<h5>분야별 한 줄</h5><ul class="annual-month-lines">{lines}</ul>' if lines else "") +
        f'<p class="annual-month-todo"><span class="annual-month-row"><strong>할 일</strong><span>{escape(reading["do"])}</span></span>'
        f'<span class="annual-month-row"><strong>피할 일</strong><span>{escape(reading["avoid"])}</span></span></p></article>')


def _log_validation(reading, month_readings):
    """규격 위반은 사용자에게 막지 않고 로그로만 남긴다. (문구 은행 변경 시 배포 전에 잡기 위함)"""
    for issue in annual_v2.validate_year(reading):
        logger.warning("연간 풀이 규격 위반 %s", issue)
    for idx, r in enumerate(month_readings, start=1):
        for issue in annual_v2.validate_month(r):
            logger.warning("월별 풀이 규격 위반 %s번째 %s", idx, issue)
    seen = {}
    for idx, r in enumerate(month_readings, start=1):
        for sentence in r["sentences"]:
            if sentence in seen:
                logger.warning("월별 문장 반복 %r (%s월, %s월)", sentence, seen[sentence], idx)
            seen.setdefault(sentence, idx)


def build_annual_overall_report(core: MyeongriCoreResult, user_name: str, year: int) -> dict:
    """Keep calculation/evidence unchanged; render the approved annual structure."""
    name = user_name or "회원"
    birth_date = to_solar(core.input.birth_date, core.input.calendar_type, core.input.is_leap_month)
    representative = max(date(year, 7, 1), birth_date)
    if representative.year != year:
        raise ValueError("출생 전 연도의 운세는 생성할 수 없어요.")
    timing, _, _ = calculate_timing(core.input, core.natal_facts.pillars, target_date=representative)
    selection = select_overall_domains(core, "annual", timing=timing)
    natal = select_overall_domains(core, "natal")
    reading = _annual_reading(selection, core, timing, year)
    from app.engine.services import annual_voice
    from app.engine.services.now_me_copy import DAY_MASTER_ROWS
    day_pillar = (getattr(core.natal_facts, "pillars", None) or {}).get("day")
    day_stem = getattr(day_pillar, "stem", None)
    reading["image"] = annual_voice.year_image(day_stem, reading.get("god"))
    center = next((a["label"] for a in reading["areas"] if a["central"]), None)
    reading["tags"] = annual_voice.hashtags((DAY_MASTER_ROWS.get(day_stem) or {}).get("label"), reading.get("title"), center)

    # 같은 사람·같은 해에는 항상 같은 글, 다른 사람이면 다른 글이 되도록 시드를 고정한다.
    ledger = CopyLedger(seed_from(birth_date.isoformat(), year))
    months, cards, composed = [], [], []
    seen_advice: set = set()   # 같은 처방은 한 해에 한 번
    contract = _contract_months(core, birth_date, year)   # 12/29 부동산·큰 계약: 그달 '재물' 한 줄을 바꿀 달
    for month in range(1, 13):
        target = date(year, month, 15)
        if target < birth_date:
            if (year, month) < (birth_date.year, birth_date.month):
                cards.append(f'<article data-report-month="{month}" class="annual-month" style="border-left:4px solid #2D6A4F"><h4>{month}월 · 출생 전 기간</h4></article>')
                continue
            target = birth_date
        month_timing, _, _ = calculate_timing(core.input, core.natal_facts.pillars, target_date=target)
        month_selection = select_overall_domains(core, "monthly", timing=month_timing)
        month_reading = _monthly_reading(month_selection, ledger, month, selection.get("focal_god"), target,
                                         grade=_month_grade(core, target))
        if contract and month in contract:
            annual_contract.apply_month(month_reading, contract[month])
        composed.append(month_reading)
        months.append(dict(month=month, representative_date=target.isoformat(),
                           interpretation=month_selection, reading=month_reading))
        cards.append(_render_month_card(month, month_reading, seen_advice))
    if contract is not None:
        reading["extras"] = [annual_contract.year_extra(core, year, contract), *(reading.get("extras") or [])]
    if reading.get("basis"):
        _extend_areas(reading, _month_focus_lines(months))
    # 11/15: 한 해의 앞뒤 모양(좋음·주의 달 분포)을 총운에 녹인다. 상·하반기 칸은 따로 두지 않는다.
    grades = {m["month"]: (m["reading"].get("grade") or {}).get("key") for m in months}
    reading["overview"] = reading["overview"] + [s for s in annual_depth.year_shape(grades)
                                                 if s not in reading["overview"]]
    _log_validation(reading, composed)

    content = (
        f'<div class="annual-reading" data-overall-version="{OVERALL_VERSION}" '
        f'data-narrative-version="{NARRATIVE_VERSION}" data-copy-version="{annual_v2.COPY_V2_VERSION}" '
        f'data-report-year="{year}" data-representative-date="{representative.isoformat()}">'
        f'{_render_year(reading)}'
        f'{_render_basis_box(reading)}'
        '<h3>12개월 흐름</h3>'
        '<p class="annual-note" data-period-basis="monthly">각 달 15일의 절기 월주를 대표값으로 사용했어요. '
        '출생한 달의 15일이 출생 전이면 출생일을 사용하며, 출생 전 달은 제외해요. '
        '달마다 그달에 들어오는 기운과 두드러지는 분야를 바탕으로 취할 태도와 할 일을 안내해요. '
        '좋음·보통·주의는 그달 월주가 타고난 사주와 맺는 관계(충·형·합, 필요한 기운 등)를 오늘의 운세와 같은 산식으로 매긴 것입니다. '
        '달력의 1일을 운의 전환일로 보거나 월 전체의 변화, 특정 사건의 날짜를 예측한 것은 아니에요.</p>'
        + "".join(cards) + '</div>')
    content = lift_notes(content)          # 원국·대운 근거는 칸 끝 '풀이 근거'로(12/22)
    for area in reading["areas"]:
        area["sentences"] = [strip_notes(s) for s in area["sentences"]]
        area["text"] = " ".join(area["sentences"])
        area["paragraphs"] = {k: [strip_notes(s) for s in v] for k, v in (area.get("paragraphs") or {}).items()}
    return dict(
        title=f"{year}년 {escape(name)}님의 올해·월별 운세",
        content=content, engine_version=OVERALL_VERSION,
        narrative_version=NARRATIVE_VERSION, copy_version=annual_v2.COPY_V2_VERSION,
        month_schema="dalha.month.v3", report_year=year,
        evidence_summary=dict(annual=selection, natal=natal, months=months),
        reading=reading,
    )
