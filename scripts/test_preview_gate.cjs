// 12/10 정오님: 테마운 6종 같은 미리보기 틀 — 무료 칸 그대로 + 마지막 무료 칸 흐림 + 잠긴 목차 + 버튼 한 곳.
// 서버 모양 세 가지(잠금 목록 있음 / 없음 / 사업운처럼 안쪽 흐림 있음)를 네트워크 없이 확인한다.
const {JSDOM, ResourceLoader, VirtualConsole} = require('jsdom');
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const root = path.join(__dirname, '..');
class Resources extends ResourceLoader {
    fetch(url) {
        const u = new URL(url);
        if (u.origin === 'https://dalha.example' && u.pathname.startsWith('/assets/')) {
            const file = path.join(root, u.pathname);
            if (fs.existsSync(file)) return Promise.resolve(fs.readFileSync(file));
        }
        return null;
    }
}
const FIXTURES = process.argv[2] ? JSON.parse(fs.readFileSync(process.argv[2], 'utf8')) : {
    career: '<div class="theme-reading"><section data-paywall="free"><h2>01 하나</h2><p>가</p></section>'
        + '<section data-paywall="free"><h2>02 둘</h2><p>나</p></section><hr data-paywall-boundary="career">'
        + '<section data-paywall="locked"><ul data-locked-toc><li><span class="locked-num">03</span> 셋</li><li><span class="locked-num">04</span> 넷</li></ul></section>'
        + '<a data-paywall-cta="theme-career">🔒 열람</a><details class="reading-evidence"><summary>근거</summary></details></div>',
    study: '<div class="theme-reading"><section data-paywall="free"><h2>01</h2></section><section data-paywall="free"><h2>02</h2></section>'
        + '<a data-paywall-cta="theme-study">열람</a><details class="reading-evidence"><summary>근거</summary></details></div>',
    venture: '<div class="theme-reading"><section data-paywall="free"><h2>01</h2></section><section data-paywall="free"><h2>02</h2></section>'
        + '<section data-paywall="free"><h2>03</h2><div data-paywall-fade>둘째 함정</div></section><a data-paywall-cta="theme-venture">보기</a></div>',
};
(async () => {
    const dom = new JSDOM(fs.readFileSync(path.join(root, 'index.html'), 'utf8'), {
        url:'https://dalha.example/', runScripts:'dangerously', resources:new Resources(),
        pretendToBeVisual:true, virtualConsole:new VirtualConsole(),
        beforeParse(w) {
            w.scrollTo = () => {}; w.HTMLElement.prototype.scrollIntoView = () => {};
            w.fetch = async () => { throw Error('Offline test'); };
            w.alert = () => {};
            w.Kakao = {isInitialized:() => true, Auth:{login:() => {}}};
        }
    });
    const w = dom.window, doc = w.document;
    await new Promise(r => w.addEventListener('load', r));
    // 12/25 정오님: 테마운 위 '풀이 대상' 한 줄(서버 main._basis_detail 과 같은 모양)
    assert.equal(w.eval(`readingSubjectText({name:'정오', gender:'male', birth_year:1974, birth_month:3, birth_day:15, calendar_type:'solar', sijin_index:4})`),
        '정오 · 남성 · 1974년 3월 15일(양력) · 진시');
    assert.equal(w.eval(`readingSubjectText({name:'하린', gender:'female', birth_year:1998, birth_month:6, birth_day:2, calendar_type:'lunar', sijin_index:-1, birth_hour:14, birth_minute:5})`),
        '하린 · 여성 · 1998년 6월 2일(음력) · 오후 2시 5분');
    assert.equal(w.eval(`readingSubjectText({name:'민', gender:'male', birth_year:2000, birth_month:1, birth_day:1, sijin_index:-1})`),
        '민 · 남성 · 2000년 1월 1일(양력) · 태어난 시 모름');
    // 평생·올해운세에도 풀이 대상 줄, 샘플(가상 인물)에는 내 사주를 쓰지 않는다
    w.eval(`currentSajuProfile = {name:'정오', gender:'male', birth_year:1974, birth_month:3, birth_day:15, calendar_type:'solar', sijin_index:4}`);
    w.eval(`openReadingReport(-1, {status:'free', report_key:'sinnian', report_year:2026, report_title:'올해운세', report_content:'<p>본문</p>'})`);
    assert.equal(w.document.getElementById('readingReportMeta').textContent, '풀이 대상 · 정오 · 남성 · 1974년 3월 15일(양력) · 진시');
    w.eval(`openReadingReport(-1, {status:'sample', report_key:'daewoon', report_title:'평생운세', report_content:'<p>본문</p>', sample_name:'지아', sample_label:'1983년생 여성'})`);
    assert.equal(w.document.getElementById('readingReportMeta').hidden, true);
    // 궁합: 두 사람, 두 줄. 상대 정보가 없는 옛 궁합은 줄을 숨긴다
    w.eval(`serverUnlockedReports = [{report_key:'gunghap', report_title:'궁합', report_content:'<p>궁합</p>', for_current_saju:true,
        basis_detail:'정오 · 남성 · 1974년 3월 15일(양력) · 진시', partner_detail:'하린 · 여성 · 1990년 5월 15일(음력) · 오후 2시 5분'},
        {report_key:'gunghap', report_title:'옛 궁합', report_content:'<p>궁합</p>', for_current_saju:true}]`);
    w.eval(`openReadingReport(0)`);
    assert.equal(w.document.getElementById('readingReportMeta').textContent,
        '풀이 대상 · 정오 · 남성 · 1974년 3월 15일(양력) · 진시\n상대 · 하린 · 여성 · 1990년 5월 15일(음력) · 오후 2시 5분');
    w.eval(`openReadingReport(1)`);
    assert.equal(w.document.getElementById('readingReportMeta').hidden, true);
    w.eval(`closeArchiveDetailModal && closeArchiveDetailModal()`);
    for (const [key, content] of Object.entries(FIXTURES)) {
        w.eval(`themePreviewCache[${JSON.stringify(key)}] = {content:${JSON.stringify(content)}, price_coins:220, on_sale:true, subOption:'기본'}`);
        const wrap = w.eval(`buildThemePreview(${JSON.stringify(key)})`);
        const free = [...wrap.querySelectorAll('section[data-paywall="free"]')];
        const gates = wrap.querySelectorAll('[data-preview-gate]');
        assert.equal(gates.length, 1, `${key}: 버튼 묶음은 한 곳`);
        assert.equal(wrap.querySelectorAll('[data-paywall-cta],[data-paywall="locked"],hr[data-paywall-boundary]').length, 0, `${key}: 서버 잠금 상자·링크·경계선 제거`);
        assert.equal(wrap.querySelectorAll('.d-gate-cta').length, 1, `${key}: 결제 버튼 하나`);
        const pitch = w.eval(`GATE_PITCH[${JSON.stringify(key)}]`);
        assert.equal(wrap.querySelector('.d-gate-cta .d-cta-label').textContent, pitch ? `${pitch.name} 보기` : '내 풀이 보기');
        const actions = gates[0].querySelector('.d-gate-actions');
        assert.equal(actions.firstElementChild, actions.querySelector('.d-gate-cta'), `${key}: 먹색 버튼이 먼저(폭 전체)`);
        assert.equal(actions.querySelector('.d-gate-sample').textContent, '샘플 보기', `${key}: 그 아래 샘플 보기`);
        assert.equal(wrap.querySelector('.d-preview-label').textContent, '내 풀이 일부', `${key}: 미리보기 본문 위 '내 풀이 일부'`);
        assert.equal(free[0]?.querySelectorAll(':scope > .d-veil').length ?? 1, 1, `${key}: 흐림은 아래 띠 하나(블러)`);
        assert.match(wrap.querySelector('.d-gate-cta .d-cta-price').textContent, /^220 /);
        assert.equal(wrap.querySelector('.d-gate-seal').getAttribute('aria-hidden'), 'true');
        assert.ok(!wrap.textContent.includes('🔒'), `${key}: 자물쇠 이모지 없음`);
        assert.equal(free.length, 1, `${key}: 미리보기는 첫 칸 하나만`);
        assert.equal(wrap.querySelectorAll('.reading-evidence, .reading-caption').length, 0, `${key}: 풀이 근거·안내 문구는 미리보기에 없음`);
        assert.equal(free[0].nextElementSibling, gates[0], `${key}: 버튼 묶음은 첫 칸 바로 아래`);
        assert.ok(free[0].classList.contains('d-fade') && free[0].classList.contains('d-crop'), `${key}: 첫 칸은 3분의 2쯤에서 흐림`);
        assert.equal(wrap.querySelectorAll('[data-paywall-fade]').length, 0, `${key}: 다른 흐림 장치 없음`);
        assert.equal(gates[0].querySelectorAll('.d-gate-toc, .d-gate-more').length, 0, `${key}: 목차는 보여 주지 않음(12/11)`);
        // 12/16 정오님: 개수 대신 열면 알게 되는 것, 가진 복채 한 줄, 다시 보기는 보관함
        assert.equal(gates[0].querySelector('.d-gate-head').textContent, pitch ? pitch.head : gates[0].querySelector('.d-gate-head').textContent);
        if (!pitch) assert.match(gates[0].querySelector('.d-gate-head').textContent, /^이어서 \d+개 풀이가 더 있어요$/);
        assert.equal(gates[0].querySelector('.d-gate-sub').textContent, pitch ? pitch.sub : '열면 내 사주로 끝까지 이어서 읽어요.');
        assert.equal(gates[0].querySelectorAll('.d-gate-balance').length, 1, `${key}: 가진 복채는 한 줄`);   // 12/29 정오님: 전체 화면이 위쪽 잔액을 가려서
        assert.equal(actions.nextElementSibling.textContent, '한 번 열어 둔 풀이는 보관함에서 언제든 다시 볼 수 있어요.');
        assert.ok(!/복채/.test(gates[0].textContent.replace(gates[0].querySelector('.d-cta-price').textContent, '').replace(gates[0].querySelector('.d-gate-balance').textContent, '')), `${key}: '복채'는 가격과 가진 복채 한 줄에만`);
        const kids = [...gates[0].querySelector('.d-gate-sheet').children].map(e => e.className);
        assert.ok(kids.indexOf('d-gate-head') < kids.findIndex(c => c.includes('d-gate-actions')), `${key}: 안내 다음 버튼 묶음`);
    }
    // 12/16 정오님: 잔액과 상관없이 버튼 이름은 같다. 모자라면 누른 뒤 충전 창에서 모자란 만큼만 알린다.
    w.eval(`currentCoin = 100; currentUserId = 'user_t'; serverUnlockedReports = [];
        themePreviewCache.wealth = {content:${JSON.stringify(FIXTURES.career)}, price_coins:220, on_sale:true, subOption:'기본'}`);
    const poor = w.eval(`buildThemePreview('wealth')`);
    assert.equal(poor.querySelector('.d-gate-cta .d-cta-label').textContent, '재물운 보기');
    assert.match(poor.querySelector('.d-gate-cta .d-cta-price').textContent, /^220 /, '가격은 그대로');
    await w.eval(`handleUnlockReportOnServer('wealth', 220)`);
    assert.ok(!doc.getElementById('chargeModal').classList.contains('hidden'), '모자라면 충전 창');
    assert.equal(doc.getElementById('chargeNeed').textContent, '재물운을 열려면 120 복채가 더 필요해요.');
    // 12/29: 버튼 아래 내 복채 한 줄, 충전 창의 합계
    assert.equal(poor.querySelector('.d-gate-actions').children[1].textContent, '내 복채 100');
    assert.equal(doc.getElementById('chargeCost').textContent, '220');
    assert.equal(doc.getElementById('chargeHave').textContent, '100');
    assert.match(doc.getElementById('chargeModal').textContent.replace(/\s+/g, ' '), /내 복채 ?100 ?필요한 복채 ?220 ?재물운을 열려면 120 복채가 더 필요해요\. ?C?300 복채/, '내 복채 → 필요한 복채 → 모자란 만큼 → 상품(12/30)');
    assert.doesNotMatch(doc.getElementById('chargeModal').textContent, /남아요/, '남는 복채는 적지 않는다(12/30)');
    // 충전 완료 → 보던 풀이로 잇는 버튼(저절로 열지 않음)
    const realFetch = w.fetch, calls = [];
    w.fetch = async (url) => { if (url !== '/api/usage') calls.push(url); return {ok: true, json: async () => ({new_balance: 400, test_only: true})}; };
    w.eval(`openPgModal(300, 2900, '300 복채')`); await w.eval(`processPgPaymentOnServer()`);
    assert.ok(!doc.getElementById('chargeDoneModal').classList.contains('hidden'));
    assert.equal(doc.getElementById('chargeDoneAmount').textContent, '300');
    assert.equal(doc.getElementById('chargeDoneBalance').textContent, '400');
    assert.match(doc.getElementById('chargeDoneActions').textContent, /^재물운 보기220 /);
    assert.equal(calls.length, 1, '충전만 하고 풀이는 사지 않는다');
    // 보던 풀이 없이 충전하면 확인만
    doc.querySelector('#chargeDoneActions .d27-text-btn').click();   // 2027 새 화면: 보조 버튼은 글자 '닫기'
    assert.ok(doc.getElementById('chargeDoneModal').classList.contains('hidden'));
    // 2027 새 화면: 충전 창이 전체 화면이라 머리 잔액이 가려져 내 복채는 늘 보이고, 필요한 복채 줄만 숨는다
    w.eval(`openChargeStore()`); assert.ok(!doc.getElementById('chargeSums').hidden); assert.ok(doc.getElementById('chargeCostRow').hidden);
    w.eval(`openPgModal(300, 2900, '300 복채')`); await w.eval(`processPgPaymentOnServer()`);
    assert.equal(doc.getElementById('chargeDoneActions').textContent, '확인');
    doc.querySelector('#chargeDoneActions button').click();
    w.fetch = realFetch;
    w.eval(`closeChargeStore(); openChargeStore()`);
    assert.ok(doc.getElementById('chargeNeed').hidden, '그냥 열면 모자란 줄 없음');
    w.eval(`closeChargeStore(); currentUserId = null`);
    // 12/16: 해시태그는 태그 단위로 묶는다(글자는 그대로)
    const tagBox = doc.createElement('div');
    tagBox.innerHTML = '<p class="theme-tags">#곧게뻗은큰나무 #현실을읽는감각의사람 #남는것부터따지기</p>';
    w.polishReading(tagBox);
    assert.deepEqual([...tagBox.querySelectorAll('.theme-tag')].map(n => n.textContent), ['#곧게뻗은큰나무', '#현실을읽는감각의사람', '#남는것부터따지기']);
    assert.equal(tagBox.textContent, '#곧게뻗은큰나무 #현실을읽는감각의사람 #남는것부터따지기');
    // 12/16: 샘플을 닫고 돌아오면 서버를 다시 부르지 않고(로딩 없이) 받아 둔 미리보기를 그린다. 샘플 화면의 '닫기' 표시는 지운다.
    {
        let calls = 0;
        w.fetch = async (url) => { if (url !== '/api/usage') calls++; throw Error('Offline test'); };
        w.eval(`currentUserId = 'user_t'; currentCoin = 1000;
            themePreviewCache.business = {content:${JSON.stringify(FIXTURES.career)}, price_coins:390, on_sale:true, subOption:'기본', owner:'user_t'};
            openThemePage('business', {restoreScroll: 0});
            document.getElementById('archiveDetailModal').dataset.sample = 'true';
            sampleReturnKey = 'business'; sampleReturnScroll = 0;
            dismissReadingReport();`);
        const modal = doc.getElementById('archiveDetailModal');
        const body = doc.getElementById('archiveModalBody');
        assert.equal(calls, 0, '샘플에서 돌아올 때 서버를 다시 부르지 않음');
        assert.ok(!modal.classList.contains('hidden'));
        assert.equal(body.querySelectorAll('.theme-intro-loading').length, 0, '로딩 문구 없음');
        assert.equal(body.querySelectorAll('[data-preview-gate]').length, 1, '보던 미리보기 그대로');
        assert.equal(modal.dataset.sample, undefined, '샘플 표시는 지움');
        assert.equal(doc.getElementById('themeReport_business'), null, '목록 칸 미리보기는 없앰');
        assert.ok(doc.getElementById('concern-business').classList.contains('hidden'), '목록 아래 소개 칸은 펼치지 않음');
        w.eval(`dismissReadingReport()`);
        w.fetch = async () => { throw Error('Offline test'); };
    }
    // 곧 열려요 상태: 버튼 대신 안내 글
    w.eval(`DALHA_SOON_REPORTS.add('career'); themePreviewCache.career.on_sale = false`);
    const soon = w.eval(`buildThemePreview('career')`);
    assert.equal(soon.querySelectorAll('.d-gate-cta').length, 0);
    assert.equal(soon.querySelector('[data-preview-gate] .lock-soon').textContent, '전체 풀이는 곧 열려요');
    // 평생운세(12/10 정오님: 450 복채): 서버가 원국표 + 1번 칸 + 잠긴 제목만 보낸다 → 봉한 한 장 + 450 버튼
    const lifetime = '<div class="long-reading lifetime-v3" data-lifetime-v3="1"><section data-lifetime-section="head"><div class="pc-grid">표</div></section>'
        + '<section class="lifetime-v3-section" data-lifetime-section="map" data-paywall="free"><h3>1. 나는 어떤 그림으로 태어났을까</h3><p>본문</p></section>'
        + '<section data-paywall="locked"><ul data-locked-toc><li><span class="locked-num">02</span> 나를 움직이는 진짜 성격</li>'
        + '<li><span class="locked-num">03</span> 남들 눈에 먼저 보이는 나</li><li><span class="locked-num">04</span> 다섯 자리의 나</li>'
        + '<li><span class="locked-num">05</span> 내 인생의 계절</li><li><span class="locked-num">06</span> 한마디</li></ul></section></div>';
    const box = doc.getElementById('daewoonBox');
    w.eval(`paintDaewoonFree(${JSON.stringify({status:'preview', content:lifetime, price_coins:450, on_sale:true})}, document.getElementById('daewoonBox'))`);
    assert.ok(!box.classList.contains('hidden'));
    assert.equal(box.querySelectorAll('[data-paywall="locked"]').length, 0);
    assert.equal(box.querySelector('.d-gate-cta .d-cta-price').textContent, '450 복채');
    assert.ok(box.querySelector('.d-gate-sample'), '평생운세도 샘플 보기');
    assert.equal(box.querySelector('.d-gate-head').textContent, '나는 어떤 사람이고, 어디쯤 와 있을까');
    assert.equal(box.querySelector('.d-gate-cta .d-cta-label').textContent, '평생운세 보기');
    assert.equal(box.querySelector('.d-gate-toc'), null, '평생운세도 목차 없음');
    assert.ok(box.querySelector('section[data-paywall="free"]').classList.contains('d-crop'));
    // 2027-01-01 시안(Saju-Mine): 원국표는 위 '나의 원국' 칸 하나 — 미리보기 머리(표)는 빼고 위 칸은 보인다
    assert.equal(box.querySelector('.pc-grid'), null, '원국표가 두 번 나오지 않게 미리보기 머리 뺌');
    assert.ok(!doc.getElementById('sajuEvidence').classList.contains('hidden'), '위 원국·오행 칸은 보임');
    assert.equal(box.querySelector('section[data-paywall="free"] .s27-chap-num').textContent, '01');
    // 평생운세를 산 사람: '풀이 보기' 버튼이 그 자리에 보여야 한다(12/10 버튼이 사라지던 문제)
    w.eval(`currentUserId='u1'; serverUnlockedReports=[{report_key:'daewoon',report_title:'평생운세',report_content:'<p>본문</p>',created_at:'2026.12.10'}]; refreshReportEntrypoints();`);
    assert.ok(!box.classList.contains('hidden'), '산 사람: 평생운세 칸 보임');
    assert.equal([...box.querySelectorAll('button')].map(b => b.textContent)[0], '풀이 보기');
    assert.equal(box.querySelector('[data-preview-gate]'), null);
    console.log(`PASS: preview gate — ${Object.keys(FIXTURES).join(', ')}, lifetime, lifetime owner`);
    w.close();
})().catch(e => { console.error(e); process.exit(1); });
