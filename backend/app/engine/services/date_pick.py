"""날짜 고르기(택일) — 날짜 계산 (2027-01-01 정오님 "추천대로").

사주로 먼저 거르고(홈과 같은 daily_score.evaluate), 생기복덕으로 순서를 정하고, 건제·황도·손 없는 날로 거든다.
글은 date_pick_copy.py. 규칙의 이유와 시험 결과는 프로젝트 문서 proposal-2027-01-01-date-picking.
"""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

from korean_lunar_calendar import KoreanLunarCalendar
from lunar_python import Solar

from app.engine.facts.hidden_stems import get_hidden_stems
from app.engine.facts.relationship_candidates import _PAIR_PUNISHMENTS, _SELF_PUNISHMENTS
from app.engine.facts.ten_gods import get_ten_god
from app.engine.services import daily_score as ds
from app.engine.services.daily_domain_rules import GROUP
from app.engine.shensha.engine import _DAY_STEM_RULES

BRANCHES = '子丑寅卯辰巳午未申酉戌亥'
CLASH = dict(zip(BRANCHES, '午未申酉戌亥子丑寅卯辰巳'))
SIX = dict(zip('子丑寅亥卯戌辰酉巳申午未', '丑子亥寅戌卯酉辰申巳未午'))
TRIADS = ('申子辰', '亥卯未', '寅午戌', '巳酉丑')
WONJIN = dict(zip('子未丑午寅酉卯申辰亥巳戌', '未子午丑酉寅申卯亥辰戌巳'))
TRAVEL = {b: t for g, t in (('寅午戌', '申'), ('申子辰', '寅'), ('巳酉丑', '亥'), ('亥卯未', '巳')) for b in g}

# dom: 이 분야가 '주의'인 날은 뺀다 / gods: 그날 들어오면 반가운 기운 / good·bad: 건제 / son: 손 없는 날을 본다
TOPICS = {
    'contract': dict(dom=('금전',), gods={'resource', 'wealth'}, good='成定執', bad='', son=False),
    'move': dict(dom=('사람',), gods=set(), good='成開定', bad='閉', son=True),
    'open': dict(dom=('금전', '일'), gods={'output', 'wealth'}, good='成開滿', bad='閉', son=True),
    'interview': dict(dom=('일',), gods={'officer', 'output', 'resource'}, good='成開定', bad='閉', son=False),
    'meet': dict(dom=('사람',), gods=set(), good='建執成開平定', bad='除危閉', son=True),
}
OFFICE_TOPICS = ('contract', 'interview')   # 상대가 쉬는 날이면 할 수 없는 일: 공휴일을 뺀다
DAYS = ('any', 'weekday', 'weekend')
MONTHS = {'meet': (3, 6)}                  # 두 사람에게 맞는 날은 드물어 기간을 길게 잡는다
DEFAULT_MONTHS = (1, 2, 3)
PICKS, GAP = 3, 7

# 시진: (지지, 말하는 시각)
SLOTS = {
    'contract': (('未', '오후 2시쯤'), ('午', '낮 12시쯤'), ('申', '오후 4시쯤'), ('巳', '오전 10시쯤')),
    'interview': (('未', '오후 2시쯤'), ('巳', '오전 10시쯤'), ('申', '오후 4시쯤'), ('午', '낮 12시쯤')),
    'move': (('巳', '오전 10시쯤'), ('未', '오후 2시쯤'), ('午', '낮 12시쯤'), ('辰', '오전 8시쯤'), ('申', '오후 4시쯤')),
    'open': (('巳', '오전 10시쯤'), ('午', '낮 12시쯤'), ('未', '오후 2시쯤'), ('申', '오후 4시쯤'), ('酉', '저녁 6시쯤')),
    'meet': (('午', '낮 12시쯤'), ('酉', '저녁 6시쯤'), ('未', '오후 2시쯤')),
}

# ── 달력 ──────────────────────────────────────────────

def _lunar_to_solar(year, month, day):
    k = KoreanLunarCalendar()
    k.setLunarDate(year, month, day, False)
    return date(k.solarYear, k.solarMonth, k.solarDay)


# 선거일·임시공휴일처럼 규칙으로 나오지 않는 공휴일. 새로 정해지면 여기에 더한다.
EXTRA_HOLIDAYS = frozenset({date(2028, 4, 12)})      # 국회의원 선거일


@lru_cache(maxsize=16)
def holidays(year):
    """(공휴일 전체, 설·추석 연휴). 대체공휴일 포함."""
    feast, subst = set(), set()
    fixed = {date(year, 1, 1), date(year, 6, 6)}
    for center in (_lunar_to_solar(year, 1, 1), _lunar_to_solar(year, 8, 15)):
        days = [center + timedelta(i) for i in (-1, 0, 1)]
        feast.update(days)
        if any(d.weekday() == 6 for d in days):      # 설·추석은 일요일과 겹칠 때만
            subst.add(days[-1])
    moved = {date(year, m, d) for m, d in ((3, 1), (5, 1), (5, 5), (7, 17), (8, 15), (10, 3), (10, 9), (12, 25))}
    moved.add(_lunar_to_solar(year, 4, 8))
    allday = fixed | feast | moved
    extra = set()
    for base in sorted(subst) + sorted(d for d in moved if d.weekday() >= 5 or d in feast):
        nxt = base + timedelta(1)
        while nxt.weekday() >= 5 or nxt in allday or nxt in extra:
            nxt += timedelta(1)
        extra.add(nxt)
        if base in subst:
            feast.add(nxt)
    return frozenset(allday | extra | {d for d in EXTRA_HOLIDAYS if d.year == year}), frozenset(feast)


@lru_cache(maxsize=2000)
def day_facts(d):
    lunar = Solar.fromYmd(d.year, d.month, d.day).getLunar()
    k = KoreanLunarCalendar()
    k.setSolarDate(d.year, d.month, d.day)
    return dict(gz=ds.day_ganji(d), month=ds.calendar_ganji(d)[1],
                jian=lunar.getZhiXing().translate(str.maketrans('满执开闭', '滿執開閉')),
                bright=lunar.getDayTianShenType().startswith('黄'), son=k.lunarDay % 10 in (9, 0))


# ── 생기복덕: 세는나이 본궁 괘를 상·중·하·중·상·중·하·중 순서로 뒤집는다 ──
_TRIGRAM = {'乾': (1, 1, 1), '兌': (0, 1, 1), '離': (1, 0, 1), '震': (0, 0, 1),
            '巽': (1, 1, 0), '坎': (0, 1, 0), '艮': (1, 0, 0), '坤': (0, 0, 0)}
_NAME = {v: k for k, v in _TRIGRAM.items()}
_SEAT = {'坎': '子', '艮': '丑寅', '震': '卯', '巽': '辰巳', '離': '午', '坤': '未申', '兌': '酉', '乾': '戌亥'}
_MALE = '離坤兌乾坎艮震巽'
_FEMALE = '坎乾兌坤離巽震艮'
LUCK_ORDER = (('생기', 0), ('천의', 1), ('절체', 2), ('유혼', 1), ('화해', 0), ('복덕', 1), ('절명', 2), ('귀혼', 1))
BEST_LUCK = ('생기', '천의', '복덕')
BAD_LUCK = ('화해', '절명')


@lru_cache(maxsize=300)
def luck_by_branch(age, gender):
    lines, out = list(_TRIGRAM[(_MALE if gender == 'male' else _FEMALE)[age % 8]]), {}
    for name, i in LUCK_ORDER:
        lines[i] ^= 1
        for b in _SEAT[_NAME[tuple(lines)]]:
            out[b] = name
    return out


# ── 사람 ──────────────────────────────────────────────

class Person:
    def __init__(self, core, name, gender, birth_year):
        """birth_year: 음력 설 기준이 아니라 태어난 양력 해(세는나이 = 그해 - 태어난 해 + 1)."""
        self.core, self.name, self.gender, self.birth_year = core, name, gender, birth_year
        self.pillars = core.natal_facts.pillars
        self.stem, self.branch = self.pillars['day'].stem, self.pillars['day'].branch
        self.year_branch = self.pillars['year'].branch
        self.noble = _DAY_STEM_RULES['heavenly_noble'][self.stem]
        self.counts = dict.fromkeys(('peer', 'output', 'wealth', 'officer', 'resource'), 0)
        for name_, p in self.pillars.items():
            if p is None:
                continue
            if name_ != 'day':
                self.counts[self.group(p.stem)] += 1
            self.counts[self.branch_group(p.branch)] += 1
        self._eval = {}

    def group(self, stem):
        return GROUP[get_ten_god(self.stem, stem)]

    def branch_group(self, branch):
        return self.group(get_hidden_stems(branch).stems[0].stem)

    def luck(self, d):
        return luck_by_branch(d.year - self.birth_year + 1, self.gender)[day_facts(d)['gz'][1]]

    def evaluate(self, d):
        if d not in self._eval:
            self._eval[d] = ds.evaluate(self.core, day_facts(d)['gz'], d)
        return self._eval[d]

    def harmony(self, branch):
        """내 자리(일지)와 짝이 되는 글자인가: 육합·삼합(같은 글자 제외)."""
        return SIX[branch] == self.branch or (branch != self.branch and
                                              any(branch in g and self.branch in g for g in TRIADS))


def punishes(a, b):
    """두 지지가 형인가(자형 포함). daily_score 의 'day지 형'은 해·달에 같은 글자가 있으면 빠져서 쓰지 않는다."""
    return a in _SELF_PUNISHMENTS if a == b else frozenset((a, b)) in _PAIR_PUNISHMENTS


def judge(person, d, topic):
    """그날이 이 사람의 이 일에 맞는가. 뺄 날이면 None."""
    rule, facts, ev = TOPICS[topic], day_facts(d), person.evaluate(d)
    branch, names = facts['gz'][1], {n for n, _ in ev['items']}
    if (ev['score'] < 70 or facts['jian'] == '破' or CLASH[branch] in (person.branch, person.year_branch)
            or punishes(branch, person.branch) or person.luck(d) in BAD_LUCK
            or any(ev['domain_rules'][k]['tier'] == '주의' for k in rule['dom'])):
        return None
    bonus, own = 0, set()
    for k in rule['dom']:
        if ev['domain_rules'][k]['tier'] == '좋음':
            bonus += 8
            own.add('domain')
    groups = (person.group(facts['gz'][0]), person.branch_group(branch))
    if set(groups) & rule['gods']:
        bonus += 4
        own.add('god')
    if topic in ('move', 'meet') and (person.harmony(branch) or '삼합' in names):
        bonus += 5
        own.add('harmony')
    if topic in ('move', 'open') and branch in (TRAVEL[person.branch], TRAVEL[person.year_branch]):
        bonus += 3
        own.add('travel')
    if facts['jian'] in rule['good']:
        bonus += 3
    if facts['jian'] in rule['bad']:
        bonus -= 4
    bonus += 2 * facts['bright'] + 3 * (rule['son'] and facts['son'])
    luck = person.luck(d)
    return dict(d=d, gz=facts['gz'], score=ev['score'], groups=groups, own=own, luck=luck, jian=facts['jian'],
                son=facts['son'], tier=2 if luck in BEST_LUCK else 1, rank=bonus * 2 + (ev['score'] - 80) / 2)


def allowed(d, topic, weekdays):
    full, feast = holidays(d.year)
    if weekdays == 'weekday' and (d.weekday() >= 5 or d in full):
        return False
    if weekdays == 'weekend' and d.weekday() < 5 and d not in full:
        return False
    return d not in (full if topic in OFFICE_TOPICS else feast)


def window(start, months):
    y, m = divmod(start.year * 12 + start.month - 1 + months, 12)
    end = date(y, m + 1, 1)
    return [start + timedelta(i) for i in range((end - start).days)] if start.day == 1 else \
        [start + timedelta(i) for i in range(30 * months)]


def find(person, topic, start, months=3, weekdays='any', partner=None):
    """좋은 날 전부(날짜순)와 그중 고른 날(가장 좋은 날부터)."""
    good = []
    for d in window(start, months):
        if not allowed(d, topic, weekdays):
            continue
        r = judge(person, d, topic)
        if not r:
            continue
        if partner is not None:
            # 두 사람의 날: 어느 쪽에도 걸리지 않고, 적어도 한 사람에게는 좋은 날(80점~)이며 반길 이유가 있는 날
            branch = r['gz'][1]
            q = judge(partner, d, topic)
            if (not q or branch in (WONJIN[partner.branch], WONJIN[person.branch])
                    or max(r['score'], q['score']) < 80 or not (r['own'] or q['own'])):
                continue
            r.update(partner=q, tier=min(r['tier'], q['tier']), rank=(r['rank'] + q['rank']) / 2)
        elif r['score'] < 80 or not r['own']:
            continue
        good.append(r)
    picks = []
    for r in sorted(good, key=lambda r: (-r['tier'], -r['rank'], r['d'])):
        if len(picks) < PICKS and all(abs((r['d'] - x['d']).days) >= GAP and r['gz'] != x['gz'] for x in picks):
            picks.append(r)
    return good, picks


def best_time(people, branch, topic):
    """그날 가장 편한 시각. 누구에게도 부딪히지 않고, 그날·내 자리와 짝이 되거나 귀인이 되는 때."""
    best = None
    for i, (b, label) in enumerate(SLOTS[topic]):
        if CLASH[b] == branch or any(CLASH[b] == p.branch for p in people):
            continue
        pair = SIX[b] == branch or (b != branch and any(b in g and branch in g for g in TRIADS))
        value = 2 * pair + sum(2 * p.harmony(b) + 2 * (b in p.noble) for p in people)
        if best is None or value > best[0]:
            best = (value, label)
    return best[1] if best else SLOTS[topic][0][1]


def own_times(person):
    """날짜를 못 고를 때 쓰는 시간: (편한 때, 비켜 갈 때 또는 None)."""
    hours = (('未', '오후 2시 앞뒤'), ('巳', '오전 10시 앞뒤'), ('申', '오후 4시 앞뒤'), ('午', '낮 12시 앞뒤'), ('辰', '오전 8시 앞뒤'))
    free = [(2 * person.harmony(b) + 2 * (b in person.noble), -i, label) for i, (b, label) in enumerate(hours)
            if CLASH[b] != person.branch]
    return max(free)[2], next((label for b, label in hours if CLASH[b] == person.branch), None)


def clash_days(person, topic, start, months, weekdays, limit=6):
    return [d for d in window(start, months) if allowed(d, topic, weekdays)
            and CLASH[day_facts(d)['gz'][1]] == person.branch][:limit]
