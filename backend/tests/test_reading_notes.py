"""풀이 근거 분리(2026-12-22): 문장 은행의 ⟦근거⟧는 본문에서 빠져 칸 끝에 모이고, 결제 전 미리보기에는 실리지 않는다."""
import datetime as dt
import random
import re

import pytest

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import (build_lifetime_career_report, build_lifetime_health_report, build_lifetime_love_report,
                                 build_lifetime_overall_report, build_lifetime_study_report, build_lifetime_wealth_report)
from app.engine.services.theme_voice import lift_notes, month_text
from app.engine.services.venture import build_venture_report
from app.engine.services.family import build_family_report

THEMES = (build_lifetime_love_report, build_lifetime_career_report, build_lifetime_wealth_report,
          build_lifetime_health_report, build_lifetime_study_report, build_venture_report, build_family_report)
GODS = re.compile(r"비견|겁재|식신|편재|정재|편관|정관|편인|정인|상관견관|재다신약|신강재약|지장간|일지|월지|역마|공망")


def _cores(n):
    rnd = random.Random(1222)
    for _ in range(n):
        yield calculate_myeongri_core(BirthInput(
            name="검사", gender=rnd.choice(["male", "female"]), birth_date=dt.date(1950, 1, 1) + dt.timedelta(days=rnd.randrange(20000)),
            birth_time=dt.time(rnd.randrange(24), 30)), target_date=dt.date(2026, 12, 22))


def _body(html):
    html = re.sub(r"<details.*?</details>|<div class=\"lifetime-why\">.*?</div>", "", html, flags=re.S)
    return re.sub(r"<[^>]+>", " ", html)


def test_lift_notes_moves_to_section_end_once():
    html = "<section x><p>가요⟦나예요⟧. 다요⟦나예요⟧.</p></section><p>밖이에요⟦라예요⟧.</p>"
    out = lift_notes(html)
    assert out.startswith("<section x><p>가요. 다요.</p><div class=\"lifetime-why\">")
    assert out.count("나예요") == 1 and "라예요" not in out and "밖이에요." in out
    assert "lifetime-why" not in lift_notes(html, show=False)


def test_month_text_connects_by_grade():
    assert month_text("달이에요⟦{m}월이에요⟧.", "쉬세요.", 7, "caution") == "달이에요⟦7월이에요⟧. 이럴 땐 쉬세요."
    assert month_text("달이에요.", "쉬세요.", 7, "good") == "달이에요. 그러니 쉬세요."
    assert month_text("", "쉬세요.", 7, "good") == "쉬세요."


@pytest.mark.parametrize("build", THEMES)
def test_theme_body_has_no_terms_and_no_markers(build):
    for core in _cores(12):
        paid, free = (build(core, "검사", is_unlocked=u)["content"] for u in (True, False))
        assert not re.search(r"[⟦⟧]|\{\w+\}", paid + free)
        assert "lifetime-why" not in free           # 12/10: 미리보기에는 풀이 근거가 없다
        assert "lifetime-why" in paid
        assert not GODS.findall(_body(paid)), GODS.findall(_body(paid))


def test_lifetime_has_no_markers():
    for core in _cores(12):
        assert not re.search(r"[⟦⟧]", build_lifetime_overall_report(core, "검사")["content"])
