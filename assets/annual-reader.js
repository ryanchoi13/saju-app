// View-only partition of the purchased document. PDF always uses its saved source.
window.formatAnnualReading = function(body) {
    // Apply this copy edit to saved originals in the reader and full PDF too.
    body.querySelectorAll('.annual-evidence p').forEach(paragraph => {
        const walker = document.createTreeWalker(paragraph, NodeFilter.SHOW_TEXT);
        while (walker.nextNode()) {
            walker.currentNode.textContent = walker.currentNode.textContent.replace(
                '생활 조언으로 표시한 분야에는 특정한 사건이나 길흉 판단을 덧붙이지 않았습니다.', '');
        }
    });
    body.querySelectorAll('[data-report-month]').forEach(card => {
        const heading = card.querySelector(':scope > h4');
        if (heading && !heading.querySelector('.annual-month-label')) {
            const title = heading.textContent;
            const boundary = title.indexOf(' · ');
            if (boundary >= 0) {
                const label = document.createElement('span');
                label.className = 'annual-month-label'; label.textContent = title.slice(0,boundary);
                const message = document.createElement('span');
                message.className = 'annual-month-message'; message.textContent = title.slice(boundary+3);
                heading.replaceChildren(label,message);
            }
        }
        const opening = card.querySelector(':scope > p');
        if (opening?.childNodes.length === 1 && opening.firstChild.nodeType === 3) {
            opening.firstChild.textContent = opening.textContent.replace(/^\d{1,2}월 [\s\S]*?님의 풀이입니다\.\s*/, '');
        }
        // 이미 저장된 풀이(옛 마크업)도 새 월별 카드 모양으로 맞춘다: 총운이 근거·처방 앞, 근거·처방/할 일·피할 일은 라벨 칸+글 칸
        const gradeBox = card.querySelector(':scope > p.annual-month-grade');
        const flowLine = card.querySelector(':scope > p.annual-month-flow');
        if (gradeBox && flowLine && (gradeBox.compareDocumentPosition(flowLine) & Node.DOCUMENT_POSITION_FOLLOWING)) {
            card.insertBefore(flowLine, gradeBox);
        }
        card.querySelectorAll(':scope > p.annual-month-grade, :scope > p.annual-month-todo').forEach(box => {
            if (box.querySelector('.annual-month-row')) return;
            const rows = [];
            box.childNodes.forEach(node => {
                if (node.nodeName === 'STRONG') rows.push({ label: node.textContent, text: '' });
                else if (node.nodeName !== 'BR' && rows.length) rows[rows.length - 1].text += node.textContent;
            });
            if (!rows.length) return;
            box.replaceChildren(...rows.map(row => {
                const line = document.createElement('span'); line.className = 'annual-month-row';
                const label = document.createElement('strong'); label.textContent = row.label;
                const text = document.createElement('span'); text.textContent = row.text.trim();
                line.append(label, text);
                return line;
            }));
        });
    });
    // 2027-01-01: '이달의 초점 · 일' — 초점 분야 글자만 빨강(화면에서만, 원문은 그대로)
    body.querySelectorAll('[data-report-month] > h5').forEach(h => {
        if (h.querySelector('.annual-focus-word') || h.children.length) return;
        const m = h.textContent.match(/^(이달의 초점)\s*(·\s*.+)$/);
        if (!m) return;
        const word = document.createElement('span');
        word.className = 'annual-focus-word'; word.textContent = m[2];
        h.replaceChildren(document.createTextNode(m[1] + ' '), word);
    });
    body.querySelectorAll('.annual-kind').forEach(el => el.remove());
    body.querySelectorAll('.annual-note').forEach(el => {
        if (el.textContent.startsWith('분야별로 계산에서 드러나는 주제와 생활 조언을 구분해')) el.remove();
    });
    body.querySelectorAll('.annual-domain > h3').forEach(heading => {
        if (heading.querySelector('.annual-domain-label')) return;
        const title = heading.textContent;
        const boundary = title.indexOf(' · ');
        if (boundary < 0) return;
        const label = document.createElement('span');
        label.className = 'annual-domain-label'; label.textContent = title.slice(0,boundary);
        const message = document.createElement('span');
        message.className = 'annual-domain-message'; message.textContent = title.slice(boundary+3);
        // 올해의 중심: 다른 분야와 같은 제목 줄을 쓰고, 제목 오른쪽 칩으로만 표시한다.
        if (heading.parentElement?.dataset.central === 'true' && label.textContent === '올해의 중심') {
            label.className = 'annual-focus-chip';
            heading.replaceChildren(message, label);
            return;
        }
        heading.replaceChildren(label,message);
    });
};
window.setupAnnualReader = function(body, navigation) {
    window.formatAnnualReading(body);
    const source = body.querySelector('.annual-reading');
    const cards = source ? [...source.querySelectorAll('[data-report-month]')] : [];
    if (!cards.length) return false; // Older documents remain readable in full.
    const yearPanel = document.createElement('section');
    yearPanel.id = 'annualYearPanel';
    const monthPanel = document.createElement('section');
    monthPanel.id = 'annualMonthPanel';
    const yearCopy = source.cloneNode(true);
    yearCopy.querySelectorAll('[data-report-month]').forEach(el => el.remove());
    const monthHeading = [...yearCopy.querySelectorAll('h3')].find(el => el.textContent.trim() === '12개월 흐름');
    if (monthHeading?.nextElementSibling?.classList.contains('annual-note')) monthHeading.nextElementSibling.remove();
    monthHeading?.remove();
    yearPanel.append(yearCopy);
    const choices = document.createElement('div');
    choices.className = 'annual-reader-months';
    choices.setAttribute('role', 'group');
    choices.setAttribute('aria-label', '월 선택');
    const TERM_HANJA = {'소한':'小寒','입춘':'立春','경칩':'驚蟄','청명':'淸明','입하':'立夏','망종':'芒種',
                        '소서':'小暑','입추':'立秋','백로':'白露','한로':'寒露','입동':'立冬','대설':'大雪'};
    const monthBody = document.createElement('div');
    monthBody.className = 'annual-selected-month';
    monthBody.setAttribute('aria-live', 'polite');
    monthPanel.append(choices, monthBody);
    body.replaceChildren(yearPanel, monthPanel);
    const monthButtons = cards.map(card => {
        const button = document.createElement('button');
        button.type = 'button';
        button.textContent = `${card.dataset.reportMonth}월`;
        button.onclick = () => {
            [...choices.children].forEach(el => el.setAttribute('aria-pressed', String(el === button)));
            // 달마다 계절 그림 한 장(장식). 그림이 없으면 풀이만 보인다.
            // 12/08: 그 달을 여는 절기 이름을 그림 위에 얹는다(풀이 문장에는 날짜만).
            const art = document.createElement('figure');
            art.className = 'annual-month-figure';
            const img = document.createElement('img');
            img.className = 'annual-month-art';
            img.src = `/assets/season/months/${String(card.dataset.reportMonth).padStart(2, '0')}.webp`;
            img.alt = ''; img.loading = 'lazy'; img.decoding = 'async';
            img.onerror = () => art.remove();
            art.append(img);
            const term = card.dataset.term;
            if (term) {
                const tag = document.createElement('figcaption');
                tag.className = 'annual-month-term';
                tag.textContent = TERM_HANJA[term] ? `${term} ${TERM_HANJA[term]}` : term;
                art.append(tag);
            }
            monthBody.replaceChildren(art, card.cloneNode(true));
        };
        choices.append(button);
        return button;
    });
    const today = new Intl.DateTimeFormat('en-US', {timeZone:'Asia/Seoul', year:'numeric',month:'numeric',day:'numeric'}).formatToParts(new Date());
    const year = Number(today.find(p => p.type === 'year').value);
    const month = Number(today.find(p => p.type === 'month').value);
    const day = Number(today.find(p => p.type === 'day').value);
    const reportYear = Number(source.dataset.reportYear);
    // 달은 절기로 나뉜다(예: 12월 카드 = 대설 12/7 ~ 1/4). 처음 열 카드는 오늘이 든 절기 기간으로 고른다.
    // 기간 줄이 없는 옛 문서는 양력 월로 고른다.
    const key = (y, m, d) => y * 10000 + m * 100 + d;
    const todayKey = key(year, month, day);
    let selected = cards.findIndex(card => {
        const m = Number(card.dataset.reportMonth);
        const hit = (card.querySelector('.annual-month-period')?.textContent || '').match(/(\d+)월\s*(\d+)일[\s\S]*?(?:부터|~)[\s\S]*?(\d+)월\s*(\d+)일/);
        if (!hit || Number(hit[1]) !== m) return false;
        const endMonth = Number(hit[3]);
        const endYear = endMonth < m ? reportYear + 1 : reportYear;
        return key(reportYear, m, Number(hit[2])) <= todayKey && todayKey <= key(endYear, endMonth, Number(hit[4]));
    });
    if (selected < 0) selected = reportYear === year ? cards.findIndex(c => Number(c.dataset.reportMonth) === month) : 0;
    monthButtons[Math.max(0, selected)].click();
    navigation.replaceChildren();
    const panels = [yearPanel, monthPanel];
    const scrollPositions = [0, 0];
    let active = 0;
    // 2027-01-01 정오님(Read-Annual-Month): 안쪽 탭 이름. 2027-01-02: 지난 해 풀이도 여기서 열리므로 '올해' 대신 연도
    [reportYear ? `${reportYear}년 총운` : '올해 총운', '월별 풀이'].forEach((label, i) => {
        const button = document.createElement('button');
        button.type = 'button'; button.textContent = label;
        button.id = `annualReaderTab${i}`;
        button.setAttribute('role','tab');
        button.setAttribute('aria-controls',panels[i].id);
        panels[i].setAttribute('role','tabpanel');
        panels[i].setAttribute('aria-labelledby',button.id);
        button.onclick = () => {
            scrollPositions[active] = body.scrollTop;
            active = i;
            panels.forEach((panel,j) => panel.hidden = i !== j);
            [...navigation.children].forEach((tab,j) => {
                tab.setAttribute('aria-selected',String(i === j)); tab.tabIndex = i === j ? 0 : -1;
            });
            body.scrollTop = scrollPositions[i];
        };
        button.onkeydown = event => {
            if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
            event.preventDefault();
            const next = event.key === 'Home' ? 0 : event.key === 'End' ? 1 : 1-i;
            navigation.children[next].click(); navigation.children[next].focus();
        };
        navigation.append(button);
    });
    navigation.setAttribute('role','tablist');
    navigation.firstElementChild.click();
    return true;
};

window.ANNUAL_PRINT_STYLE = `
    @page { size:A4; margin:18mm 16mm; }
    body { font-family:sans-serif; font-size:11pt; line-height:1.8; color:var(--c-ink,#1D2129); }
    h2,h3,h4,h5 { break-after:avoid; page-break-after:avoid; }
    h3 { font-size:15pt; margin-top:24pt; }
    h4 { font-size:13pt; }
    h5 { font-size:11pt; }
    p { orphans:3; widows:3; margin:0 0 10pt; }
    .annual-month { break-before:auto; page-break-before:auto; border:0!important; }
    .annual-month + .annual-month { margin-top:60pt; }
    .annual-overview > h3:first-child { color:var(--c-ink,#1D2129); }
    .annual-kind { display:none; }
    .annual-domain-label { display:block; color:var(--c-ink,#1D2129); font-size:11pt; margin-bottom:6pt; }
    .annual-domain-message { display:block; font-size:14pt; }
    .annual-domain[data-central="true"] .annual-domain-message { display:inline; }
    .annual-focus-chip { display:inline-block; vertical-align:middle; margin-left:6pt; padding:1pt 7pt; border:0; border-radius:1pt; background:#B5341F; color:#FDFCF9; font-size:9pt; font-weight:800; }
    .annual-month-label { display:block; color:var(--c-ink,#1D2129); font-size:14pt; margin-bottom:9pt; }
    .annual-month-message { display:block; font-size:14pt; }
    .annual-note,.annual-evidence { font-size:9pt; color:#59636D; }
    button { display:none; }
`;
