"""오늘의 이야기 문장 연결(2026-12-22): 이어 주는 말이 몰리지 않고, 앞말을 되풀이하지 않는다."""
import datetime as dt
import random

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import daily_rx, daily_story as S


def test_thin_links_keeps_one_per_paragraph_and_two_per_day():
    seen = {}
    assert S._thin_links("일이 몰려요. 그러니 쉬세요. 그러니 자요.", seen) == "일이 몰려요. 그러니 쉬세요. 자요."
    assert S._thin_links("바빠요. 그러니 쉬세요.", seen) == "바빠요. 그러니 쉬세요."
    assert S._thin_links("바빠요. 그러니 쉬세요.", seen) == "바빠요. 쉬세요."


def test_tail_is_linked_only_right_after_the_scene():
    assert S._link_tail("도움을 주는 사람이 가까이 와요.", [], "advice", "막힌 일은 물어보세요.", "길").startswith("그러니 ")
    assert S._link_tail("도움을 주는 사람이 가까이 와요.", ["몸이 가벼워요."], "advice", "막힌 일은 물어보세요.", "길") == "막힌 일은 물어보세요."
    assert S._link_tail("일이 꼬여요.", [], "ATTITUDE", "이런 날은 쉬어요.", "흉") == "이런 날은 쉬어요."


def test_echo_after_the_reason_line_is_dropped():
    seq = ["사람들과 마음이 잘 통해요.", "대화가 순조로워요.", "만나도 좋아요."]
    assert S._drop_echo("애정·관계", "하루가 무거워도 가까운 사람과는 마음이 잘 맞아요.", seq) == seq[1:]
    assert S._drop_echo("건강", "하루가 무거워도 몸은 회복이 빨라요.", ["잠을 푹 잘 수 있어요.", "a", "b"])[0] == "잠을 푹 잘 수 있어요."


def test_rendered_days_keep_the_link_budget():
    rnd = random.Random(22)
    for _ in range(10):
        core = calculate_myeongri_core(BirthInput(
            name="검사", gender="female", birth_date=dt.date(1955, 1, 1) + dt.timedelta(days=rnd.randrange(18000)),
            birth_time=dt.time(rnd.randrange(24), 30)), target_date=dt.date(2026, 12, 23))
        story = daily_rx.render_day(core, "x", dt.date(2026, 12, 23) + dt.timedelta(days=rnd.randrange(60)))["story"]
        paras = [story["overall"]] + [s["text"] for s in story["sections"]]
        for w in ("그러니 ", "그럴 땐 ", "특히 "):
            counts = [sum(x.startswith(w) for x in S.sents(p)) for p in paras]
            assert max(counts) <= 1 and sum(counts) <= S.LINK_DAY_MAX, paras
        assert not any(S.sents(p)[0].startswith(("그러니 ", "그럴 땐 ", "이때 ")) for p in paras), paras
