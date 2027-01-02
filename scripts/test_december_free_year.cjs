// 12/10 정오님: 12월에는 다음 해 올해운세만 팔고, 끝나 가는 올해는 무료. 2027-01-01 시안: 버튼 'N년 운세 보기' + 오른쪽 '590 복채'.
const {JSDOM, ResourceLoader, VirtualConsole} = require('jsdom');
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const root = path.join(__dirname, '..');
class Resources extends ResourceLoader { fetch(url) { const u = new URL(url);
    if (u.origin === 'https://dalha.example' && u.pathname.startsWith('/assets/')) { const f = path.join(root, u.pathname); if (fs.existsSync(f)) return Promise.resolve(fs.readFileSync(f)); }
    return null; } }
const FREE = {status:'free', report_key:'sinnian', report_year:2026, report_title:'정오님 2026년 운세', created_at:'2026.12.10',
    report_content:'<div class="annual-reading" data-report-year="2026"><section><h3>올해의 흐름</h3><p>총운</p></section><section data-report-month="12"><h3>12월</h3><p>이달</p></section></div>'};
(async () => {
    let calls = [];
    const dom = new JSDOM(fs.readFileSync(path.join(root, 'index.html'), 'utf8'), {url:'https://dalha.example/', runScripts:'dangerously',
        resources:new Resources(), pretendToBeVisual:true, virtualConsole:new VirtualConsole(),
        beforeParse(w) { w.scrollTo = () => {}; w.HTMLElement.prototype.scrollIntoView = () => {}; w.alert = () => {};
            w.Kakao = {isInitialized:() => true, Auth:{login:() => {}}};
            w.fetch = async (url) => { calls.push(String(url)); if (String(url).includes('/api/reports/annual-free')) return {ok:true, json:async () => FREE}; throw Error('offline'); }; }});
    const w = dom.window, doc = w.document;
    await new Promise(r => w.addEventListener('load', r));
    w.eval(`koreaYearMonth = () => ({year:2026, month:12}); currentUserId='u1'; serverUnlockedReports=[]; refreshReportEntrypoints();`);
    const buy = doc.getElementById('btnSinnian'), free = doc.getElementById('btnSinnianFreeYear');
    assert.equal(buy.querySelector('.d-cta-label').textContent + ' · ' + buy.querySelector('.d-cta-price').textContent, '2027년 운세 보기 · 590 복채');
    assert.equal(doc.getElementById('annualBigPictureYear').textContent, '2027년의');
    assert.equal(doc.getElementById('annualFacts').textContent, '2027년 운세 + 월별 풀이');
    assert.equal(doc.getElementById('annualTocYear').textContent, '2027년 총운');
    assert.ok(!free.classList.contains('hidden'));
    assert.equal(free.textContent, '2026년 운세 보기 (무료)');
    await w.openFreeYearReading();
    assert.ok(calls.some(u => u.includes('/api/reports/annual-free')));
    assert.ok(!doc.getElementById('archiveDetailModal').classList.contains('hidden'));
    assert.match(doc.getElementById('archiveModalBody').textContent, /총운/);
    const next = doc.querySelector('#archiveModalBody .free-year-next .d-gate-cta');
    assert.ok(next, '무료 풀이 끝에 다음 해 버튼');
    assert.equal(next.querySelector('.d-cta-label').textContent, '2027년 운세 보기');
    assert.equal(next.querySelector('.d-cta-price').textContent, '590 복채');
    w.dismissReadingReport();
    // 올해 것을 이미 산 사람: 무료 버튼 대신 원래 '풀이 보기'
    w.eval(`serverUnlockedReports=[{report_key:'sinnian', report_year:2026, report_title:'2026', report_content:'<p>산 풀이</p>', created_at:'2026.02.01'}]; refreshReportEntrypoints();`);
    assert.ok(free.classList.contains('hidden'));
    // 12월이 아니면 무료 버튼 없음
    w.eval(`koreaYearMonth = () => ({year:2027, month:3}); serverUnlockedReports=[]; refreshReportEntrypoints();`);
    assert.ok(free.classList.contains('hidden'));
    assert.equal(buy.querySelector('.d-cta-label').textContent + ' · ' + buy.querySelector('.d-cta-price').textContent, '2027년 운세 보기 · 590 복채');
    assert.equal(doc.getElementById('annualBigPictureYear').textContent, '2027년의');
    console.log('PASS: december free year — 2027 buy + 2026 free, owner keeps 풀이 보기, hidden outside December');
    w.close();
})().catch(e => { console.error(e); process.exit(1); });
