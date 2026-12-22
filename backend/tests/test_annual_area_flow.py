"""올해운세 분야 칸(2026-12-22): 장면과 풀이가 같은 말을 되풀이하지 않고, 원국 용어는 칸 끝 '풀이 근거'로 빠진다."""
import datetime as dt
import random
import re

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import annual_v2 as v2, annual_voice
from app.engine.services.annual import build_annual_overall_report
from app.engine.services.annual_copy import split_sentences

# 흔한 말은 겹쳐도 되풀이로 보지 않는다
STOP = {"해입", "먼저", "마음", "사람", "있어", "좋은", "하는", "보다", "가장", "올해", "하나", "시간", "공부"}


def _stems(s):
    return {w[:2] for w in re.findall("[가-힣]{2,}", s)} - STOP


def test_scene_is_not_repeated_by_the_reading():
    for god, bank in v2.GODS.items():
        for area in v2.AREA_KEYS:
            short, deep = bank["areas"][area]
            leads = [split_sentences(short)[0], split_sentences(deep)[0]]      # 할 일 문장은 장면을 이어받아도 된다
            for scene in annual_voice.area_scene(god, area):
                for lead in leads:
                    assert len(_stems(scene) & _stems(lead)) < 2, (god, area, scene, lead)


def test_settle_moves_only_direct_requests():
    """#519 에서 규칙 이름이 겹쳐 '~좋아요' 조언까지 옮겨졌던 문제의 재발 방지."""
    lead, do, _ = v2._settle_area(["모임이 많아요.", "쉬는 날을 넣으면 좋아요.", "일찍 주무세요."], [], [])
    assert lead == ["모임이 많아요.", "쉬는 날을 넣으면 좋아요."] and do == ["일찍 주무세요."]


def test_connects_only_adjacent_pairs():
    short = "모임이 많은 해입니다. 쉬는 날을 넣어 두면 가벼워요."
    assert v2._connect_advice(split_sentences(short), short, None)[1].startswith("그러니 ")
    assert v2._connect_advice(["쉬는 날을 넣어 두면 가벼워요."], short, None) == ["쉬는 날을 넣어 두면 가벼워요."]


def test_area_terms_go_to_the_note():
    rnd = random.Random(1222)
    for _ in range(12):
        core = calculate_myeongri_core(BirthInput(
            name="검사", gender=rnd.choice(["male", "female"]), birth_date=dt.date(1950, 1, 1) + dt.timedelta(days=rnd.randrange(20000)),
            birth_time=dt.time(rnd.randrange(24), 30)), target_date=dt.date(2026, 12, 22))
        report = build_annual_overall_report(core, "검사", 2027)
        assert not re.search("[⟦⟧]", report["content"] + str(report["reading"]["areas"]))
        areas = re.findall(r'<section class="annual-domain".*?</section>', report["content"], re.S)
        assert len(areas) == 5 and any("lifetime-why" in a for a in areas)
        for a in areas:
            body = re.sub(r'<div class="lifetime-why">.*?</div>', "", a, flags=re.S)
            assert not re.search("원국|일간|일지|재성|관성|인성|비겁|식상|대운", re.sub("<[^>]+>", "", body)), body
        assert not v2.validate_year(report["reading"]), v2.validate_year(report["reading"])


def test_no_bank_sentence_is_silently_dropped():
    """겹치는 구절이 있으면 _settle_area 가 문장을 통째로 뺀다. 은행 문장끼리 겹쳐 앞 문장만 남는 일이 없어야 한다."""
    for god in v2.GODS:
        for domain, area in v2.ENGINE_TO_AREA.items():
            for mode in ("base", "join", "change", "mixed", "recovery"):
                pick = [dict(domain=domain, mode=mode, source_ids=[])]
                year = v2.compose_year(dict(focal_god=god, primary_domains=[domain], selected=pick, candidates=pick))
                for block in year["areas"]:
                    short, deep = v2.GODS[god]["areas"][block["area"]]
                    want = annual_voice.area_scene(god, block["area"]) + split_sentences(short) + split_sentences(deep)
                    if block["central"]:
                        want += split_sentences(v2.MODE_NOTE.get(block["area"], {}).get(mode) or "")
                    text = " ".join(block["sentences"])
                    assert not [s for s in want if s not in text], (god, block["area"], mode)


def test_so_never_introduces_a_warning():
    """'그러니 …하면 기준이 무너져요'처럼 주의 문장에 할 일 연결어가 붙지 않는다."""
    for god in v2.GODS:
        for block in v2.compose_year(dict(focal_god=god))["areas"]:
            for s in block["sentences"]:
                assert not (s.startswith(("그러니", "그럴 땐")) and v2._WARNING_END.search(s)), s
