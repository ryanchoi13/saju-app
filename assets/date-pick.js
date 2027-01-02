// 날짜 고르기(택일) 화면 (2027-01-01 정오님). 계산·글은 서버(date_pick*.py), 여기서는 고르고 사는 일만 한다.
(() => {
    const PRICE = 390, KEY = 'datepick';
    const $ = id => document.getElementById(id);
    const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };
    const TOPICS = {
        contract: {name: '집 계약', options: {sell: '팔아요', buy: '사요', rent: '빌려요', lend: '빌려줘요'}, ask: '어떤 계약인가요?', days: 'weekday'},
        move: {name: '이사', options: {own: '내 집으로', rent: '전세·월세로'}, ask: '어떤 집으로 가나요?', days: 'any'},
        open: {name: '개업', options: {food: '음식을 팔아요', other: '그 밖의 가게'}, ask: '어떤 가게인가요?', days: 'any'},
        interview: {name: '면접', options: {}, days: 'weekday'},
        meet: {name: '상견례', options: {}, days: 'weekend'},
    };
    const OFFICE = ['contract', 'interview'];
    const DAY_NAMES = {any: '상관없음', weekday: '평일만', weekend: '주말·공휴일'};
    let timer = null, asked = 0, ready = null;

    function setChips(id, rows, value) {
        const select = $(id), box = document.querySelector(`[data-chip-for="${id}"]`);
        select.replaceChildren(...Object.entries(rows).map(([v, t]) => { const o = el('option', '', t); o.value = v; return o; }));
        box.replaceChildren(...Object.entries(rows).map(([v, t]) => { const b = el('button', 'd27-chip', t); b.type = 'button'; b.dataset.value = v; return b; }));
        select.value = value ?? '';
        syncD27Chips(box.parentElement);
    }
    function topicChanged() {
        const key = $('pickTopic').value, topic = TOPICS[key];
        if (!topic) return;
        const names = Object.keys(topic.options);
        $('pickOptionField').hidden = !names.length;
        $('pickOptionLabel').textContent = topic.ask || '';
        setChips('pickOption', topic.options, null);
        $('pickPartner').hidden = key !== 'meet';
        setChips('pickMonths', key === 'meet' ? {3: '석 달', 6: '여섯 달'} : {1: '한 달', 2: '두 달', 3: '석 달'}, key === 'meet' ? '6' : '3');
        const days = {...DAY_NAMES};
        if (OFFICE.includes(key)) { delete days.weekend; }
        setChips('pickDays', days, topic.days);
        $('pickRest').hidden = false;
        refresh();
    }
    // 고른 것을 모은다. 빠진 것이 있으면 {missing: 안내}
    function collect() {
        const key = $('pickTopic').value, topic = TOPICS[key];
        if (!topic) return {missing: '무슨 일인지 골라 주세요.'};
        if (Object.keys(topic.options).length && !$('pickOption').value) return {missing: topic.ask};
        const body = {pick_topic: key, pick_option: $('pickOption').value || '', pick_start: $('pickStart').value,
            pick_months: Number($('pickMonths').value), pick_days: $('pickDays').value};
        if (key === 'meet') {
            const name = $('pickPartnerName').value.trim(), gender = $('pickPartnerGender').value;
            const [y, m, d] = ['pickPartnerYear', 'pickPartnerMonth', 'pickPartnerDay'].map(id => parseInt($(id).value));
            const time = readBirthTime('pickPartnerHour', 'pickPartnerMinute');
            if (!name || !gender || !y || !m || !d || !time.complete) return {missing: '상대방 정보를 모두 알려 주세요.'};
            const check = new Date(y, m - 1, d);
            if (check.getMonth() !== m - 1 || check.getDate() !== d) return {missing: '상대방 생년월일을 다시 확인해 주세요.'};
            Object.assign(body, {partner_name: name, partner_gender: gender, partner_birth_year: y, partner_birth_month: m, partner_birth_day: d,
                partner_calendar_type: $('pickPartnerCalendar').value, partner_sijin_index: -1, partner_birth_hour: time.hour, partner_birth_minute: time.minute});
        }
        return {body};
    }
    function say(text, strong = false) { const p = $('pickStatus'); p.textContent = text; p.classList.toggle('is-strong', strong); }
    // 사기 전에 그 기간의 좋은 날이 며칠인지만 알려 준다. 하루도 없으면 살 수 없다.
    function refresh() {
        clearTimeout(timer); ready = null; asked++;
        $('pickSubmit').disabled = true;
        const {missing, body} = collect();
        if (missing) { say(missing); return; }
        say('좋은 날을 세고 있어요…');
        const mine = asked;
        timer = setTimeout(async () => {
            try {
                const res = await fetch('/api/reports/date-pick/check', {method: 'POST', headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({user_id: currentUserId, report_key: KEY, cost: PRICE, ...body})});
                const data = await res.json();
                if (mine !== asked) return;
                if (!res.ok) { say(typeof data.detail === 'string' ? data.detail : '고른 것을 다시 확인해 주세요.'); return; }
                if (!data.count) {
                    say(body.pick_days === 'any' ? '이 기간에는 권할 만한 날이 없어요. 기간을 넓혀 보세요.' : '이 기간에는 권할 만한 날이 없어요. 기간을 넓히거나 요일을 ‘상관없음’으로 바꿔 보세요.');
                    return;
                }
                ready = {body, owned: data.owned};
                const own = Number.isInteger(data.owned);
                say(own ? '이미 구매한 풀이예요. 다시 열어 드릴게요.' : data.picks > 1
                    ? `좋은 날이 ${data.count}일 있어요. 그중 가장 나은 ${data.picks === 3 ? '사흘' : '이틀'}을 골라 드려요.` : '좋은 날이 하루 있어요. 그날을 알려 드려요.', true);
                $('pickSubmit').lastElementChild.hidden = own;
                $('pickSubmit').disabled = false;
            } catch (_) { if (mine === asked) say('연결이 원활하지 않아요. 잠시 뒤 다시 골라 주세요.'); }
        }, 250);
    }
    function fillMonths() {
        const now = koreaYearMonth(), select = $('pickStart');
        select.replaceChildren(...Array.from({length: 12}, (_, i) => {
            const n = now.month - 1 + i, y = now.year + Math.floor(n / 12), m = n % 12 + 1;
            const o = el('option', '', i ? `${y}년 ${m}월부터` : '내일부터'); o.value = `${y}-${String(m).padStart(2, '0')}`; return o;
        }));
    }
    let wired = false;
    function wire() {
        if (wired) return;
        wired = true;
        setChips('pickTopic', Object.fromEntries(Object.entries(TOPICS).map(([k, t]) => [k, t.name])), null);
        for (const [from, to] of [['partnerBirthYearSelect', 'pickPartnerYear'], ['partnerBirthMonthSelect', 'pickPartnerMonth'], ['partnerBirthDaySelect', 'pickPartnerDay'],
            ['partnerBirthHourSelect', 'pickPartnerHour'], ['partnerBirthMinuteSelect', 'pickPartnerMinute']]) {
            $(to).replaceChildren(...[...$(from).options].map(o => o.cloneNode(true)));
            $(to).selectedIndex = 0;
        }
        $('pickPartnerHour').value = 'unknown';
        syncBirthMinuteState('pickPartnerHour', 'pickPartnerMinute');
        $('pickPartnerHour').addEventListener('change', () => syncBirthMinuteState('pickPartnerHour', 'pickPartnerMinute'));
        $('pickTopic').addEventListener('change', topicChanged);
        $('datePickModal').addEventListener('change', e => { if (e.target.id !== 'pickTopic') refresh(); });
        $('pickPartnerName').addEventListener('input', refresh);
    }
    window.openDatePickModal = () => {
        if (!currentUserId) { alert('로그인해 주세요.'); return; }
        wire(); fillMonths();
        $('pickTopic').value = ''; syncD27Chips($('datePickModal'));
        ['pickRest', 'pickOptionField', 'pickPartner'].forEach(id => { $(id).hidden = true; });
        say('무슨 일인지 골라 주세요.'); $('pickSubmit').disabled = true; $('pickSubmit').lastElementChild.hidden = false;
        $('datePickModal').classList.remove('hidden'); scrollPageTop('datePickModal');
        updateCoinDisplay();
    };
    window.closeDatePickModal = () => { clearTimeout(timer); asked++; $('datePickModal').classList.add('hidden'); };
    window.confirmDatePick = () => {
        if (!ready) return;
        const {body, owned} = ready;
        closeDatePickModal();
        if (Number.isInteger(owned)) { openReadingReport(owned); return; }
        handleUnlockReportOnServer(KEY, PRICE, '기본', body.partner_name || '상대방', '', body);
    };
    // 테마운 칸을 누르면: 소개 + [날짜 고르기] + 샘플 + 이전에 고른 날
    window.renderDatePickPage = () => {
        const page = el('section', 'theme-intro-inline gunghap-page dp-page');
        const hero = el('div', 'd27-theme-hero');
        const hanja = el('span', 'd27-theme-hero-hanja', '擇'); hanja.setAttribute('aria-hidden', 'true');
        hero.append(hanja, el('p', 'd27-theme-hero-kind', '날짜 고르기'), el('h2', 'd27-theme-hero-title', '언제 하면 좋을까요?'),
            el('p', 'd27-theme-hero-lead', '계약, 이사, 개업, 면접, 상견례. 날을 정해야 하는 일이 있다면 내 사주에 맞는 날을 골라 드려요.'));
        const toc = el('ol', 'dp-toc');
        [['가장 좋은 날과 시각', '왜 그날인지까지'], ['대신할 날과 피할 날', '일정이 어긋날 때를 위해'], ['그날 챙길 것', '술술 풀릴 일, 조심할 일, 빠뜨리기 쉬운 것']]
            .forEach(([a, b]) => { const li = el('li'); li.append(el('strong', '', a), el('span', '', b)); toc.append(li); });
        const go = el('button', 'reading-primary dp-go', '날짜 고르기'); go.type = 'button';   // 값은 고른 뒤 사는 버튼에만
        go.onclick = () => openDatePickModal();
        const sample = el('button', 'd-gate-sample', '샘플 보기'); sample.type = 'button';
        sample.setAttribute('aria-label', '샘플 보기 — 가상 인물로 쓴 이사하는 날 풀이');
        sample.onclick = () => openSampleReading(KEY, PRICE, () => openDatePickPage(true));
        const more = el('div', 'dp-sample'); more.append(sample);
        page.append(hero, toc, go, more);
        const rows = serverUnlockedReports.map((report, index) => ({report, index})).filter(x => x.report.report_key === KEY).reverse();
        if (rows.length) {
            const box = el('div', 'gunghap-owned');
            box.append(el('span', 'preview-label', '이전에 고른 날'));
            rows.forEach(({report, index}) => {
                const row = el('div', 'gunghap-owned-row'), open = el('button', 'gunghap-owned-open'), del = el('button', 'gunghap-owned-del', '삭제');
                open.type = del.type = 'button';
                open.append(el('strong', '', report.report_title), el('span', '', [report.reading_context?.sub_option, reportPurchaseLabel(report)].filter(Boolean).join(' · ')));
                open.onclick = () => openReadingReport(index);
                del.setAttribute('aria-label', `${report.report_title} 삭제`);
                del.onclick = () => deleteGunghapReading(index);
                row.append(open, del); box.append(row);
            });
            page.append(box);
        }
        $('archiveModalBody').replaceChildren(page);
    };
    window.openDatePickPage = (andPick = false) => {
        window.dalhaUsage?.('preview_open', {product: KEY}, {once: true});
        openManyReadingPage('날짜 고르기', renderDatePickPage);
        if (andPick) openDatePickModal();
    };
})();
