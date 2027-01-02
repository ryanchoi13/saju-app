// 2027-01-02 정오님: 산 테마운은 '다시 읽기 ›' + 작은 구매일, 날짜 고르기는 아직 안 지난 고른 날을 보여 준다.
const {JSDOM, VirtualConsole} = require('jsdom');
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const dom = new JSDOM(fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8'), {url:'https://dalha.example/', runScripts:'dangerously',
    pretendToBeVisual:true, virtualConsole:new VirtualConsole(), beforeParse(w) { w.scrollTo = () => {}; w.alert = () => {}; w.Kakao = {isInitialized:() => true}; w.fetch = async () => { throw Error('offline'); }; }});
const w = dom.window, doc = w.document;
w.addEventListener('load', () => {
    try {
        const show = reports => w.eval(`currentUserId='u'; serverUnlockedReports=${JSON.stringify(reports)}; paintThemeChoices();`);
        const study = doc.querySelector('[data-theme-price="study"]'), love = doc.querySelector('[data-theme-price="love"]'), pick = doc.getElementById('datePickFoot');
        const before = [study.textContent, pick.textContent], texts = el => [...el.children].map(c => c.textContent);
        const pickOf = (title, best, more = {}) => ({report_key:'datepick', report_title:title, pick_best:best, created_at:'2026.12.30', report_content:'', ...more});
        show([{report_key:'study', report_title:'학업운', created_at:'2026.12.30', report_content:'<p>본문</p>'}]);
        assert.deepEqual(texts(study), ['다시 읽기 ›', '26.12.30 구매 완료']);
        assert.equal(love.textContent, '390 복채'); assert.equal(pick.textContent, '390 복채');
        show([pickOf('개업하는 날 · 5월 1일', '2999-05-01'), pickOf('이사하는 날 · 2월 13일', '2999-02-13'), pickOf('면접 보는 날 · 1월 1일', '2020-01-01')]);
        assert.deepEqual(texts(pick), ['이사하는 날 · 2월 13일 외 1건 ›', '새로 고르기 390 복채']);
        show([pickOf('면접 보는 날 · 1월 1일', '2020-01-01'), pickOf('이사하는 날 · 2월 13일', '2999-02-13', {for_current_saju:false})]);
        assert.equal(pick.textContent, '390 복채', '지난 날·다른 사주로 고른 날은 보이지 않는다');
        // 산 풀이 이름: 보관함 줄과 본문 머리도 테마운 칸과 같은 짧은 이름
        const r = (report_key, report_title, more = {}) => ({report_key, report_title, created_at:'2026.12.30', report_content:'<p>본문</p>', ...more});
        show([r('health', '정오님 정통 명리 건강·웰빙 생활흐름'), r('family', '정오님 정통 명리 부모·형제운'), r('daewoon', '정오님 정통 명리 평생운세 · 성향과 흐름'),
            r('sinnian', '정오님 2027년 운세', {report_year:2027}), r('gunghap', '정오님 & 지은님 정통 사주 궁합'), r('datepick', '이사하는 날 · 2월 13일')]);
        w.eval('renderServerArchive()');
        assert.deepEqual([...doc.querySelectorAll('.d27-archive-row')].map(e => texts(e.querySelector('.d27-archive-copy')).join(' | ')).reverse(),
            ['건강운 | 테마운 · 12월 30일 구매', '가족운 | 테마운 · 12월 30일 구매', '평생운세 | 12월 30일 구매', '2027년 운세 | 12월 30일 구매',
             '정오님 & 지은님 궁합 | 12월 30일 구매', '이사하는 날 · 2월 13일 | 택일 · 12월 30일 구매']);
        w.eval('openReadingReport(0)'); assert.equal(doc.getElementById('archiveModalTitle').textContent, '건강운');
        show([]); assert.deepEqual([study.textContent, pick.textContent], before);
        console.log('PASS: owned theme foot, upcoming picked day, back to price after the day passes'); process.exit(0);
    } catch (e) { console.error(e); process.exit(1); }
});
