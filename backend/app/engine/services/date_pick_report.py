"""날짜 고르기(택일) 풀이 조립 (2027-01-01). 계산 date_pick.py · 글감 date_pick_copy.py."""
from __future__ import annotations

from html import escape

from app.engine.facts.hidden_stems import get_hidden_stems
from app.engine.korean import josa
from app.engine.services import daily_score as ds
from app.engine.services import date_pick as dp
from app.engine.services.date_pick_copy import (
    AVOID, BLANK, DAY, DEADLINE, ELEMENT, FILLS, FORGET, HARMONY, HEADLINE, ITEMS, ITEM_TITLE, ITEM_WHY, JIAN, LABELS,
    LUCK, MATTER, MEET_FOOD, MEET_WEAR, NOBLE_YEAR, OPTIONS, SON, SPEECH, TRAVEL_LINE, WORD, ZODIAC,
)

VERSION = 'date-pick-v1'
WEEK = '월화수목금토일'
CYCLE = '木火土金水'
EL_KEY = {'木': 'wood', '火': 'fire', '土': 'earth', '金': 'metal', '水': 'water'}
STEM_EL = dict(zip('甲乙丙丁戊己庚辛壬癸', '木木火火土土金金水水'))
COMBINE = {frozenset(p) for p in ('甲己', '乙庚', '丙辛', '丁壬', '戊癸')}
WEEKDAY_NOTE = {'any': '', 'weekday': ' · 평일', 'weekend': ' · 주말'}


def day_text(d):
    return f'{d.month}월 {d.day}일 {WEEK[d.weekday()]}요일'


def _p(text):
    return f'<p>{text}</p>'


def _h(title, body):
    return f'<section><h2>{title}</h2>{body}</section>'


def _list(rows):
    return '<ul class="dp-list">' + ''.join(f'<li><b>{a}</b><span>{b}</span></li>' for a, b in rows) + '</ul>'


def _fold(title, body):
    return f'<details class="dp-fold"><summary>{title}</summary><div>{body}</div></details>'


def _main_stem(branch):
    return get_hidden_stems(branch).stems[0].stem


def _flow(nodes, seps):
    out = []
    for i, (char, el, word) in enumerate(nodes):
        if i:
            out.append(f'<i aria-hidden="true">{seps[i - 1]}</i>')
        out.append(f'<span class="dp-node"><b data-el="{EL_KEY[el]}">{char}</b><small>{word}</small></span>')
    return '<div class="dp-flow">' + ''.join(out) + '</div>'


def _element_flow(person, rec, topic):
    """나와 그날의 기운을 낳는 순서로 잇는다. 이어지지 않으면 + 로 나란히 둔다."""
    words = WORD[topic]
    nodes = {STEM_EL[person.stem]: '나'}
    for group, stem in zip(rec['groups'], (rec['gz'][0], _main_stem(rec['gz'][1]))):
        nodes.setdefault(STEM_EL[stem], words[group])
    if len(nodes) < 2:
        return ''
    # 나 → 말·솜씨가 그날 이어지는데 재물이 타고났다면 거기까지 잇는다
    me = CYCLE.index(STEM_EL[person.stem])
    out_el, wealth_el = CYCLE[(me + 1) % 5], CYCLE[(me + 2) % 5]
    if out_el in nodes and wealth_el not in nodes and person.counts['wealth'] and topic in ('contract', 'open'):
        nodes[wealth_el] = words['wealth']
    for s in range(5):
        seq = [CYCLE[(s + i) % 5] for i in range(len(nodes))]
        if set(seq) == set(nodes):
            return _flow([(e, e, nodes[e]) for e in seq], ['›'] * 4)
    mine = STEM_EL[person.stem]
    return _flow([(e, e, nodes[e]) for e in [mine] + [e for e in nodes if e != mine]], ['+'] * 4)


def _day_lines(person, rec, topic, first, used):
    """그날 들어오는 기운 이야기. 이미 쓴 기운은 건너뛴다."""
    out = []
    for g in dict.fromkeys(rec['groups']):
        if (first, g) in used:
            continue
        used.add((first, g))
        line = DAY[topic][g][0 if first else 1]
        if first and person.counts[g] == 0:
            line += ' ' + FILLS[topic][g]
        out.append(line)
        if not first:
            break
    return out


def _signs(rec, topic):
    signs = [LUCK[rec['luck']]] if rec['luck'] in LUCK else []
    if rec['jian'] in dp.TOPICS[topic]['good']:
        signs.append(JIAN[rec['jian']])
    if len(signs) == 2:
        return f'{signs[0]}이면서, {signs[1]}이기도 해요.'
    return f'{signs[0]}이에요.' if signs else ''


def _short_signs(rec, topic, told, best):
    """대신할 날: 가장 좋은 날과 같은 이름이면 짧게, 처음 나오는 이름이면 뜻까지. 똑같은 말은 한 번만."""
    if rec['luck'] in LUCK and rec['luck'] != best['luck']:
        return '' if rec['luck'] in told else (told.add(rec['luck']) or f'{LUCK[rec["luck"]]}이에요.')
    names = [f'{rec["luck"]}일'] if rec['luck'] in LUCK else []
    if rec['jian'] in dp.TOPICS[topic]['good']:
        names.append(JIAN_NAME[rec['jian']])
    key = tuple(names)
    if not names or key in told:
        return ''
    told.add(key)
    return f'{names[0]}이면서 {names[1]}이에요.' if len(names) == 2 else f'{names[0]}이에요.'


JIAN_NAME = {'成': '성일', '定': '정일', '執': '집일', '開': '개일', '滿': '만일', '建': '건일', '平': '평일(平日)'}


def _why(person, rec, topic, others):
    name = person.name
    lines = _day_lines(person, rec, topic, True, set())
    body = _p(f'{josa(_plain(rec["d"]), "은/는")} {KO[rec["gz"][0]]}{KO[rec["gz"][1]]}({rec["gz"]})일, {lines[0]}') if lines else ''
    body += _element_flow(person, rec, topic)
    body += ''.join(_p(x) for x in lines[1:])
    extra = []
    if 'harmony' in rec['own'] and topic in HARMONY:
        extra.append(HARMONY[topic].format(name=name))
    if 'travel' in rec['own'] and topic in TRAVEL_LINE:
        extra.append(TRAVEL_LINE[topic])
    if rec['son'] and topic in ('move', 'open'):
        extra.append('누구나 찾는 <b>손 없는 날</b>이기도 해요. 예약은 서두르세요.')
    body += ''.join(_p(x) for x in extra)
    signs = _signs(rec, topic)
    if signs:
        body += _p(signs)
    return body + _same_day(rec, others)


def _plain(d):
    return f'{d.month}월 {d.day}일'


def _same_day(rec, others):
    """이미 산 다른 일의 좋은 날과 겹치면 먼저 알려 준다."""
    same = [label for label, iso in others if iso == rec['d'].isoformat()]
    if not same:
        return ''
    return _p(f'이날은 <b>{escape(same[0])}</b>로도 골라 드렸던 날이에요. 한날에 두 가지를 하기 벅차면 아래 날을 쓰세요.')


# ── 상견례: 두 사람 ──

def _bond(person, rec):
    """그날의 글자가 이 사람에게 무엇인가: (세기, 글자, 뜻, 문장)."""
    stem, branch = rec['gz']
    star = 'wealth' if person.gender == 'male' else 'officer'
    main = _main_stem(branch)
    n = person.name
    found = []
    for char, s in ((stem, stem), (branch, main)):
        if person.group(s) == star:
            tied = frozenset((person.stem, s)) in COMBINE
            found.append((5 if tied else 4, char, s, '배우자', f'{n}에게 {char_ko(char, "은/는")} 배우자를 뜻하는 글자예요.'))
        elif frozenset((person.stem, s)) in COMBINE:
            found.append((3, char, s, '짝', f'{n}에게 {char_ko(char, "은/는")} 짝을 이루는 글자예요.'))
    if person.harmony(branch):
        found.append((3, branch, main, '짝', f'{char_ko(branch)}의 글자가 {n}의 배우자 자리와 짝을 이뤄요.'))
    if branch in person.noble:
        found.append((2, branch, main, '귀인', f'{n}에게 {char_ko(branch, "은/는")} 도와주는 사람, 귀인을 뜻해요.'))
    return max(found, key=lambda x: x[0]) if found else None


KO = dict(zip('甲乙丙丁戊己庚辛壬癸子丑寅卯辰巳午未申酉戌亥', '갑을병정무기경신임계자축인묘진사오미신유술해'))


def char_ko(char, pair=''):
    """기(己)는 / 갑(甲)은 — 조사는 한글 읽는 소리에 맞춘다."""
    particle = josa(KO[char], pair)[len(KO[char]):] if pair else ''
    return f'{KO[char]}({char}){particle}'


def _meet_why(people, rec, others):
    stem, branch = rec['gz']
    body = _p(f'이날은 {char_ko(stem, "과/와")} {char_ko(branch)}, 두 글자로 된 날이에요.')
    bonds = [(p, _bond(p, rec)) for p in people]
    for p, b in bonds:
        if b:
            body += _flow([(p.stem, STEM_EL[p.stem], p.name), (b[1], STEM_EL[b[2]], '그날'), ('合' if b[0] in (3, 5) else '緣', '火', b[3])], ['+', '›'])
    lines = [b[4] for _, b in bonds if b]
    if len(lines) == 2:
        body += _p(' '.join(lines) + ' 같은 날 두 사람에게 나란히 좋은 글자가 들어와요.')
    elif lines:
        quiet = next(p for p, b in bonds if not b)
        body += _p(lines[0] + f' {quiet.name}에게는 부딪히는 것 없이 잔잔한 날이라, 서로 마음 놓고 만날 수 있어요.')
    else:
        body += _p('두 사람 어느 쪽에도 부딪히는 글자가 없어요. 들뜨지 않고 차분하게 첫인사를 나누기 좋아요.')
    lucks = [(p.name, r['luck']) for p, r in zip(people, (rec, rec['partner'])) if r['luck'] in LUCK]
    signs = [f'{n}에게는 {LUCK[l]}' for n, l in lucks]
    if signs:
        body += _p((f'{signs[0]}, {signs[1]}이에요.' if len(signs) == 2 else f'{signs[0]}이기도 해요.'))
    if rec['jian'] in dp.TOPICS['meet']['good']:
        body += _p(f'{JIAN[rec["jian"]]}이라 일을 이어 가기에도 좋아요.')
    return body + _same_day(rec, others)


def _meet_alt(people, rec):
    bonds = [b[4] for b in (_bond(p, rec) for p in people) if b]
    low = min(zip(people, (rec, rec['partner'])), key=lambda x: x[1]['score'])
    tail = f' {low[0].name}에게는 평범한 날이라, {low[0].name}에게 가까운 곳으로 잡아 주세요.' if low[1]['score'] < 80 else ''
    return (bonds[0] if bonds else '두 사람 어느 쪽에도 부딪히지 않는 날이에요.') + tail


# ── 나머지 칸 ──

def _need(person, n=2):
    """이 사람에게 힘이 되는 오행: '좋음' 중 타고난 것이 적은 순서."""
    t = ds._tiers_cached(person.core)['tiers']
    have = dict.fromkeys(CYCLE, 0)
    for p in person.pillars.values():
        if p is not None:
            have[STEM_EL[p.stem]] += 1
            have[STEM_EL[_main_stem(p.branch)]] += 1
    order = {'good': 0, 'ok': 1, 'avoid': 2}
    return sorted(CYCLE, key=lambda e: (order[t[e]], have[e], CYCLE.index(e)))[:n]


def _items(person, topic):
    def why(e):
        return ITEM_WHY.format(el=ELEMENT[e], han=e, name=person.name)
    rows = [(ITEMS[topic][e][0], why(e) + ITEMS[topic][e][1]) for e in _need(person)]
    if topic == 'move':
        rows.insert(0, ('쌀을 담은 밥솥', '살림이 넉넉하라는 뜻으로 가장 먼저 들여요'))
    elif topic == 'open':
        signs = '나 '.join([ZODIAC[b] + '띠' for b in person.noble][:2]) if len(person.noble) > 1 else ZODIAC[person.noble[0]] + '띠'
        rows.append((signs + ' 손님', f'{person.name}에게 귀인이 되는 띠예요. 가까운 사람 중에 있다면 첫날 꼭 부르세요'))
    else:
        strong = max(person.counts, key=lambda g: person.counts[g])
        rows = rows[:1] + [SPEECH[strong]]
    return _h(ITEM_TITLE[topic], _list(rows))


def _matters(person, topic):
    """(술술 풀릴 일, 조심할 일). 타고난 기운이 많은 쪽과 적은 쪽에서 둘씩."""
    table, counts = MATTER[topic], person.counts
    order = ['output', 'resource', 'officer', 'wealth', 'peer']
    excess = counts['peer'] >= 3
    flow = [g for g in sorted(order, key=lambda g: -counts[g]) if counts[g] and not (g == 'peer' and excess)][:2]
    care = [g for g in sorted(order, key=lambda g: counts[g]) if g not in flow and counts[g] <= 1][:1 if excess else 2]
    return flow, (['excess'] if excess else []) + care, table


def _flow_text(person, topic, g, table, rec):
    text = table[g][1]
    if g == 'peer' and topic != 'meet' and ds.calendar_ganji(rec['d'])[0][1] in person.noble:
        text = NOBLE_YEAR.format(year=rec['d'].year) + text
    return text


def _care(person, g, table):
    if g == 'excess':
        return table[g]
    return table[g][2], f'{BLANK[g][0 if person.counts[g] == 0 else 1]} {table[g][3]}'


def _sub(rows):
    return ''.join(f'<h4>{a}</h4><p>{b}</p>' for a, b in rows)


def _folds(person, topic, option, rec):
    flow, care, table = _matters(person, topic)
    deadline, forget = DEADLINE[topic].get(option, ()), FORGET[topic][option]
    return (_fold('술술 풀릴 일', _sub((table[g][0], _flow_text(person, topic, g, table, rec)) for g in flow))
            + _fold('조심할 일', _sub(_care(person, g, table) for g in care) + (_list(deadline) if deadline else ''))
            + _fold('빠뜨리기 쉬운 것', _list(forget)))


def _meet_folds(people, rec):
    good, bad, told = [], [], set()
    for p in people:      # 두 사람에게 같은 말을 되풀이하지 않는다
        flow, care, table = _matters(p, 'meet')
        g = next((x for x in flow if ('flow', x) not in told), None)
        if g:
            told.add(('flow', g))
            good.append((f'{p.name} · {table[g][0]}', table[g][1]))
        c = next((x for x in care if ('care', x) not in told), None)
        if c:
            told.add(('care', c))
            title, text = _care(p, c, table)
            bad.append((f'{p.name} · {title}', text))
    return (_fold('술술 풀릴 일', _sub(good)) + _fold('조심할 일', _sub(bad))
            + _fold('빠뜨리기 쉬운 것', _list(FORGET['meet'][''])))


def _meet_items(people):
    me, you = people
    a, b = _need(me, 1)[0], _need(you, 1)[0]
    wear = (f'{me.name}은 {MEET_WEAR[a]}, {you.name}은 {MEET_WEAR[b]}. 각자에게 힘이 되는 색이에요' if a != b else
            f'두 사람 모두 {MEET_WEAR[a]}. 함께 힘이 되는 색이라 나란히 앉으면 더 잘 어울려요')
    food = MEET_FOOD[b] + f'. {ELEMENT[b]}({b})의 기운이 {you.name}에게 힘이 돼요'
    talker = max(people, key=lambda p: p.counts['output'])
    return _h('그날 이렇게', _list((
        ('꺼낼 이야기', f'두 사람이 어떻게 만났는지, 어릴 때 어떤 아이였는지. {talker.name}이 먼저 시작하세요'),
        ('미룰 이야기', '예단과 비용의 액수. 둘이 먼저 정한 뒤 각자 집에 전하세요'), ('옷', wear), ('음식', food))))


def _avoid(people, topic, start, months, weekdays):
    found = [(p, dp.clash_days(p, topic, start, months, weekdays)) for p in people]
    days = sorted({d for _, ds_ in found for d in ds_})[:6]
    if not days:
        return ''
    body = '<p class="dp-days">' + ' · '.join(f'{d.month}/{d.day}' for d in days) + '</p>'
    if topic == 'meet':
        parts = []
        for p, all_days in found:
            mine = [d for d in all_days if d in days]
            if mine:
                parts.append(f'{", ".join(_plain(d) for d in mine)}은 {p.name}의 배우자 자리와 부딪혀요.')
        body += _p(' '.join(parts)) + _p('한 사람에게만 나빠도 두 집안이 만나는 날로는 빼는 것이 맞아요.')
    else:
        body += _p(AVOID[topic].format(name=people[0].name))
        son = [d for d in days if dp.day_facts(d)['son']]
        if topic == 'move' and son:
            body += _p(SON.format(days=', '.join(_plain(d) for d in son), name=people[0].name))
    return _h('이날은 피하세요', body)


def _all_days(good):
    months = {}
    for r in good:
        months.setdefault((r['d'].year, r['d'].month), []).append(r['d'])
    rows = [(f'{m}월', ' · '.join(f'{d.day}일({WEEK[d.weekday()]})' for d in ds_)) for (_, m), ds_ in sorted(months.items())]
    return _fold(f'좋은 날 모두 보기 · {len(good)}일', _list(rows)) if len(good) > 1 else ''


def build(person, topic, option, start, months, weekdays, partner=None, others=()):
    """풀이 한 편. 고른 날이 없으면 None(팔지 않는다)."""
    option = option if option in OPTIONS[topic] else next(iter(OPTIONS[topic]), '')
    good, picks = dp.find(person, topic, start, months, weekdays, partner)
    if not picks:
        return None
    people = [person] + ([partner] if partner else [])
    times = [dp.best_time(people, r['gz'][1], topic) for r in picks]
    best = picks[0]
    days = dp.window(start, months)
    head = HEADLINE[topic].format(time=times[0])
    sub = OPTIONS[topic].get(option) or LABELS[topic]
    span = f'{days[0].month}월 {days[0].day}일~{days[-1].month}월 {days[-1].day}일{WEEKDAY_NOTE[weekdays]}'
    lead = ('두 분의 사주와 생기복덕을 함께 놓고, 어느 한쪽에도 부딪히지 않는 날만 남겼어요.' if partner else
            f'{span.split(" · ")[0]} 사이의 하루하루를 {person.name}의 사주와 생기복덕으로 따져서 골랐어요.')
    html = [f'<p class="reading-lead-line">{day_text(best["d"])}, {head}</p>',
            f'<p class="dp-span">{sub} · {span}</p>', _p(lead)]
    html.append(_h(f'왜 {_plain(best["d"])}일까요', _meet_why(people, best, others) if partner else _why(person, best, topic, others)))
    alts, used, told = '', set(), set()
    for r, t in zip(picks[1:], times[1:]):
        if partner:
            text = _meet_alt(people, r)
        else:
            lines = _day_lines(person, r, topic, False, used)
            signs = _short_signs(r, topic, told, best)
            text = ' '.join(x for x in ((lines or [''])[0], signs) if x)
        alts += f'<div class="dp-alt"><p class="dp-days">{day_text(r["d"])} {t}</p><p>{text}</p></div>'
    more = _all_days(good)
    if alts or more:
        html.append(_h('이날이 어렵다면', (alts or _p('이 기간에 권할 만한 날은 이날 하루예요. 기간을 넓히면 더 찾을 수 있어요.')) + more))
    if topic == 'interview':
        ease, avoid = dp.own_times(person)
        text = f'시간이라도 골라 보세요. {person.name}에게는 <b>{josa(ease, "이/가")}</b> 가장 편해요.'
        if avoid:
            text += f' {josa(avoid, "은/는")} 마음이 급해지는 시간이라, 고를 수 있다면 비켜 가세요.'
        html.append(_h('날짜를 회사가 정했다면', _p(text)))
    html.append(_avoid(people, topic, start, months, weekdays))
    html.append(_meet_items(people) if partner else _items(person, topic) if topic in ITEM_TITLE else '')
    html.append('<div class="dp-folds">' + (_meet_folds(people, best) if partner else _folds(person, topic, option, best)) + '</div>')
    html.append('<p class="dp-note">좋은 날은 일을 거드는 것이지 결과를 약속하지는 않아요.'
                + (' 세금과 권리 관계는 집마다 다르니 계약 전에 세무사와 중개사에게 확인하세요.' if topic == 'contract' else '') + '</p>')
    return dict(title=f'{LABELS[topic]} · {_plain(best["d"])}', content=f'<div class="date-pick" data-topic="{topic}">{"".join(html)}</div>',
                version=VERSION, label=LABELS[topic], best=best['d'].isoformat(), dates=[r['d'].isoformat() for r in picks], count=len(good))
