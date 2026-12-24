"""건강운·학업운이 한 사람에게 반대로 말하지 않는가 (2026-12-24 정오님).

고치기 전에는 무작위 1,000명 중 787명이 어긋났다. 규칙이 아니라 화면에 나가는 글을 직접 비교한다.
HEALTH_STUDY_N=1000 으로 사람 수를 늘려 돌릴 수 있다.
"""
import html as html_lib
import os
import random
import re
from collections import Counter
from datetime import date, time

import pytest

from app.engine.core.models import BirthInput
from app.engine.orchestrator import calculate_myeongri_core
from app.engine.services import build_lifetime_overall_report
from app.engine.services.career_copy import strength_decided
from app.engine.services.health import build_lifetime_health_report
from app.engine.services.lifetime import LIFETIME_NARRATIVE_VERSION
from app.engine.services.study import build_lifetime_study_report

N = int(os.getenv("HEALTH_STUDY_N", "150"))

WRITTEN = ("암기와 필기에 강한", "필기시험과 자격시험이")
# (이름, (풀이, 말들), (풀이, 말들)). 둘이 한 사람에게 함께 나오면 어긋난 것. rest·work = 평생운세의 칸
PAIRS = (
    ("쉼 식혀라 / 데워라", ("rest", ("쉽게 달아오르는 결이라",)), ("health", ("차가운 쪽으로 기운 체질", "사주가 서늘한 편"))),
    ("쉼 데워라 / 식혀라", ("rest", ("몸이 데워져야",)), ("health", ("사주에 열이 많은 쪽",))),
    ("쉼 치우침 없음 / 많고 적음", ("rest", ("크게 치우친 데가 없어",)), ("health", ("많고 ", "두드러지고 나머지", "적고 나머지"))),
    ("숨차지 않게 / 땀을 충분히", ("health", ("숨이 크게 차지 않는",)), ("health", ("땀을 충분히 흘리는",))),
    ("열 식혀라 / 한낮 햇볕·식지 않게", ("health", ("열을 식히고 수분을",)), ("health", ("한낮에 햇볕을", "몸이 식지 않게 하고"))),
    ("매운 것 줄여라 / 매운맛 맞음", ("health", ("맵고 뜨거운 음식보다",)), ("health", ("매운맛을 내는",))),
    ("겨울 조심 / 겨울 가벼움", ("health", ("차가운 사주라 겨울에는",)), ("health", ("겨울에는 모자란 수(水)의 기운이 채워지는",))),
    ("한여름 조심 / 여름 가벼움", ("health", ("뜨거운 사주라 한여름에는",)), ("health", ("여름에는 모자란 화(火)의 기운이 채워지는",))),
    ("비교·함께가 힘 / 비교에 흔들림", ("study", ("비교 대상이 있을 때", "서로 진도를 확인할 때")), ("study", ("옆 사람의 진도와",))),
    ("차례로 쌓음 / 기초 건너뜀", ("study", ("기초부터 차례로 쌓을", "범위를 차례대로")), ("study", ("기초 개념을 건너뛰고",))),
    ("시험에 강함 / 긴장해 굳음", ("study", ("압박이 있을 때 오히려",) + WRITTEN), ("study", ("긴장해 아는 것을",))),
    ("시험이 성적으로 / 실기형", ("study", ("시험 제도 안에서도",)), ("study", ("정해진 형식의 필기보다", "실기와 서술형에 강한"))),
    ("실력은 성적표 밖 / 필기형", ("study", ("시험 형식과 안 맞아서", "성적표 밖에서")), ("study", WRITTEN)),
    ("배우는 일 / 교과보다 다른 길", ("work", ("특히 배우고 정리하고",)), ("study", ("교과 성적보다 다른 길",))),
    ("오래 몰아붙임 / 금방 놓음", ("study", ("한 번 잡으면 오래",)), ("study", ("흥미가 식으면", "끝내기 전에 다른 데로"))),
)


def _people(n=N, seed=13):
    r = random.Random(seed)
    for _ in range(n):
        birth = date.fromordinal(date(1950, 1, 1).toordinal() + r.randrange(21000))
        clock = None if r.random() < .1 else time(r.randrange(24), 30)
        yield birth, clock, calculate_myeongri_core(
            BirthInput(name="정오", gender=r.choice(["male", "female"]), birth_date=birth, birth_time=clock,
                       time_unknown=clock is None), target_date=date(2026, 12, 24))


def _plain(text):
    return re.sub(r"\s+", " ", html_lib.unescape(re.sub(r"<[^>]+>", " ", text)))


def texts(core) -> dict:
    report = build_lifetime_overall_report(core, "정오")
    assert report["narrative_version"] == LIFETIME_NARRATIVE_VERSION      # 금지어에 걸려 옛 글로 되돌아가지 않았는지
    part = lambda key: _plain(re.search(rf'data-domain="{key}">.*?</article>', report["content"], re.S)[0])
    return dict(rest=part("rest"), work=part("work"),
                health=_plain(build_lifetime_health_report(core, "정오", is_unlocked=True)["content"]),
                study=_plain(build_lifetime_study_report(core, "정오", is_unlocked=True)["content"]))


def conflicts(core) -> list[str]:
    t = texts(core)
    hit = lambda side: any(w in t[side[0]] for w in side[1])
    out = [name for name, left, right in PAIRS if hit(left) and hit(right)]
    if not strength_decided(str(core.synthesis.strength_state or "")) and "기운이 고른 편이라 활동과" in t["health"]:
        out.append("강약 보류인데 고르다고 함")
    return out


def test_health_and_study_readings_do_not_contradict():
    found = [(str(birth), str(clock), c) for birth, clock, core in _people() for c in conflicts(core)]
    real = [f for f in found if not f[2].startswith("강약 보류")]
    print(Counter(f[2] for f in found), "사람 수", len({f[:2] for f in real}))
    assert found == []
