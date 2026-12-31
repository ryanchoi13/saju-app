"""시작 화면(assets/brand-2026/splash.js)의 절기 표가 만세력과 맞고, 그림이 모두 있는지 본다."""
import re
from datetime import datetime, timedelta
from pathlib import Path

from lunar_python import Solar

from app.engine.services.lunar_day import TERM_KO

ROOT = Path(__file__).resolve().parents[2]
JS = (ROOT / "assets/brand-2026/splash.js").read_text(encoding="utf-8")
DAYS = {int(y): [int(d) for d in row.split(",")] for y, row in re.findall(r"^    (\d{4}): \[([\d,]+)\]", JS, re.M)}
TERMS = re.findall(r"^    \['(.+?)', '(.+?)', '(.+?)', '(#\w{6})', '(.+?)'\]", JS, re.M)


def _terms_of_month(year, month):
    """그달에 드는 절기 [(날, 이름)]. 라이브러리 시각은 중국 시간이라 한 시간을 더해 한국 날짜로 본다."""
    found = set()
    for day in (1, 16):
        lunar = Solar.fromYmdHms(year, month, day, 12, 0, 0).getLunar()
        for t in (lunar.getPrevJieQi(), lunar.getNextJieQi()):
            s = t.getSolar()
            at = datetime(s.getYear(), s.getMonth(), s.getDay(), s.getHour(), s.getMinute(), s.getSecond()) + timedelta(hours=1)
            if (at.year, at.month) == (year, month):
                found.add((at.day, TERM_KO[t.getName()]))
    return sorted(found)


def test_table_matches_the_almanac_in_korean_time():
    assert sorted(DAYS) == list(range(2026, 2041))
    names = [t[0] for t in TERMS]
    for year, days in DAYS.items():
        for month in range(1, 13):
            i = (month - 1) * 2
            assert list(zip(days[i:i + 2], names[i:i + 2])) == _terms_of_month(year, month), (year, month)


def test_every_term_has_a_picture_and_a_line():
    assert len(TERMS) == 24
    for name, _hanja, art, _bg, line in TERMS:
        assert (ROOT / f"assets/season/jeolgi/{art}.webp").exists(), name
        assert line.endswith("때예요"), name   # 절기는 보름쯤 이어진다: "~날이에요"로 쓰지 않는다
