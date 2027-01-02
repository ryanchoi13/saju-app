// 2027-01-02 정오님: 폰 뒤로 가기는 앱을 끄지 않고 바로 전 화면으로 간다(assets/back-nav.js).
const {JSDOM, VirtualConsole} = require('jsdom');
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const read = f => fs.readFileSync(path.join(__dirname, '..', f), 'utf8');
const dom = new JSDOM(read('index.html'), {url:'https://dalha.example/', runScripts:'dangerously', pretendToBeVisual:true, virtualConsole:new VirtualConsole(),
    beforeParse(w) { w.scrollTo = () => {}; w.alert = () => {}; w.Kakao = {isInitialized:() => true}; w.fetch = async () => { throw Error('offline'); }; w.eval(read('assets/back-nav.js')); w.eval(read('assets/date-pick.js')); }});
const w = dom.window, $ = id => w.document.getElementById(id), tick = () => new Promise(r => setTimeout(r, 60));
const shown = id => !$(id).classList.contains('hidden'), depth = () => w.history.state?.dalhaDepth || 0;
const run = async code => { w.eval(code); await tick(); }, back = () => run('history.back()');
w.addEventListener('load', async () => {
    try {
        await run(`currentUserId='u'; serverUnlockedReports=[{report_key:'study', report_title:'학업운', created_at:'2026.12.30', report_content:'<p>본문</p>'}];
            document.getElementById('view-login-gate').classList.add('hidden'); document.getElementById('onboardingInputView').classList.add('hidden'); switchTab('today');`);
        assert.equal(depth(), 0);
        // 나의 달하 → 구매한 풀이 → 본문: 한 번에 한 화면씩
        await run(`tapTab('mypage')`); await run(`openArchiveListModal()`); await run(`openReadingReport(0)`);
        assert.equal(depth(), 3);
        await back(); assert(!shown('archiveDetailModal') && shown('archiveListModal'));
        await back(); assert(!shown('archiveListModal') && shown('view-mypage'));
        await back(); assert(shown('view-today')); assert.equal(depth(), 0);
        // 화면 안 닫기 버튼으로 닫아도 기록이 남지 않는다
        await run(`openReadingReport(0)`); await run(`closeArchiveDetailModal()`); assert.equal(depth(), 0);
        // 지나온 탭 순서대로, 오늘 탭을 누르면 비운다
        await run(`tapTab('saju')`); await run(`tapTab('theme')`); await back(); assert(shown('view-saju'));
        await run(`tapTab('theme')`); await run(`tapTab('today')`); assert.equal(depth(), 0);
        // 충전 → 결제는 자리만 바뀌고, 풀이 위에 뜬 충전 창만 닫힌다
        await run(`openReadingReport(0)`); await run(`openChargeStore()`); await run(`openPgModal(100, 1000, '복채')`);
        assert.equal(depth(), 2); await back(); assert(!shown('pgModal') && shown('archiveDetailModal'));
        await back(); assert(!shown('archiveDetailModal'));
        // 내 정보 수정·오늘 자세히 보기·샘플
        await run(`tapTab('mypage')`); await run(`reopenSajuEditForm()`); assert.equal(depth(), 2);
        await back(); assert(!shown('onboardingInputView') && shown('view-mypage')); await back();
        await run(`openDailySheet()`); await back(); assert(!$('dc3Sheet').classList.contains('is-open'));
        await run(`openThemePage('love')`); await run(`openReadingReport(-1, {report_key:'love', report_title:'샘플', report_content:'<p>s</p>', status:'sample'}); sampleReturnKey='love'; document.getElementById('archiveDetailModal').dataset.sample='true'`);
        assert.equal(depth(), 2); await back(); assert(w.eval(`themePageOpenFor('love')`)); assert.equal(depth(), 1);
        await back(); assert(!shown('archiveDetailModal')); assert.equal(depth(), 0);
        // 닫자마자 다른 창을 열어도 새 창이 닫히지 않는다
        await run(`openArchiveListModal()`); w.eval(`closeArchiveListModal()`); await Promise.resolve(); await run(`openChargeStore()`);
        assert(shown('chargeModal')); assert.equal(depth(), 1); await back(); assert(!shown('chargeModal'));
        // 모든 창이 뒤로 가기로 닫힌다
        for (const el of w.document.querySelectorAll('.modal-bg[id]')) {
            el.classList.remove('hidden'); await tick(); assert.equal(depth(), 1, el.id);
            await back(); assert(el.classList.contains('hidden'), el.id); assert.equal(depth(), 0, el.id);
        }
        console.log('PASS: phone back closes one screen at a time, tabs, sample, charge, every dialog'); process.exit(0);
    } catch (e) { console.error(e); process.exit(1); }
});
