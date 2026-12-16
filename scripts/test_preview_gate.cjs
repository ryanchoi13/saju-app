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
    for (const [key, content] of Object.entries(FIXTURES)) {
        w.eval(`themePreviewCache[${JSON.stringify(key)}] = {content:${JSON.stringify(content)}, price_coins:220, on_sale:true, subOption:'기본'}`);
        const wrap = w.eval(`buildThemePreview(${JSON.stringify(key)})`);
        const free = [...wrap.querySelectorAll('section[data-paywall="free"]')];
        const gates = wrap.querySelectorAll('[data-preview-gate]');
        assert.equal(gates.length, 1, `${key}: 버튼 묶음은 한 곳`);
        assert.equal(wrap.querySelectorAll('[data-paywall-cta],[data-paywall="locked"],hr[data-paywall-boundary]').length, 0, `${key}: 서버 잠금 상자·링크·경계선 제거`);
        assert.equal(wrap.querySelectorAll('.d-gate-cta').length, 1, `${key}: 결제 버튼 하나`);
        assert.equal(wrap.querySelector('.d-gate-cta .d-cta-label').textContent, '내 풀이 보기');
        assert.equal(wrap.querySelector('.d-gate-actions .d-gate-sample .d-sample-label').textContent, '샘플 보기', `${key}: 왼쪽 샘플 보기`);
        assert.equal(wrap.querySelector('.d-gate-actions .d-gate-sample .d-sample-hint').textContent, '가상 인물 · 전체', `${key}: 샘플은 가상 인물 전체 구성`);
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
        assert.equal(gates[0].querySelector('.d-gate-sub').textContent, '열면 내 사주로 끝까지 이어서 읽어요. 샘플은 가상 인물로 쓴 전체 구성이에요.');
        // 12/16: 버튼 아래 잔액(값은 currentCoin 그대로) — 모자라면 미리 알린다
        const balance = gates[0].querySelector('.d-gate-balance');
        assert.ok(balance && balance.nextElementSibling.classList.contains('theme-preview-note'), `${key}: 잔액 줄 → 다시 볼 때는 무료 안내`);
        assert.match(gates[0].querySelector('.d-gate-head').textContent, /^이어서 \d+개 풀이가 더 있어요$/);
        const kids = [...gates[0].querySelector('.d-gate-sheet').children].map(e => e.className);
        assert.ok(kids.indexOf('d-gate-head') < kids.findIndex(c => c.includes('d-gate-actions')), `${key}: 안내 다음 버튼 줄(샘플 · 내 풀이)`);
    }
    // 12/16: 잔액 표시 — 충분하면 남는 복채, 모자라면 모자란 복채 + '충전하고 보기'. 잔액이 바뀌면 다시 칠한다.
    w.eval(`currentCoin = 1000`);
    const rich = w.eval(`buildThemePreview('career')`);
    assert.equal(rich.querySelector('.d-gate-balance').textContent, '내 복채 1,000 · 열면 780 남아요');
    assert.equal(rich.querySelector('.d-gate-cta .d-cta-label').textContent, '내 풀이 보기');
    w.eval(`currentCoin = 100`);
    const poor = w.eval(`buildThemePreview('career')`);
    assert.equal(poor.querySelector('.d-gate-balance').textContent, '내 복채 100 · 120 복채가 모자라요');
    assert.ok(poor.querySelector('.d-gate-balance').classList.contains('is-short'));
    assert.equal(poor.querySelector('.d-gate-cta .d-cta-label').textContent, '충전하고 보기');
    assert.match(poor.querySelector('.d-gate-cta .d-cta-price').textContent, /^220 /, '가격은 그대로');
    doc.body.append(poor);
    w.eval(`currentCoin = 500; updateCoinDisplay()`);
    assert.equal(poor.querySelector('.d-gate-balance').textContent, '내 복채 500 · 열면 280 남아요', '충전하면 다시 칠한다');
    assert.equal(poor.querySelector('.d-gate-cta .d-cta-label').textContent, '내 풀이 보기');
    poor.remove();
    // 12/16: 해시태그는 태그 단위로 묶는다(글자는 그대로)
    const tagBox = doc.createElement('div');
    tagBox.innerHTML = '<p class="theme-tags">#곧게뻗은큰나무 #현실을읽는감각의사람 #남는것부터따지기</p>';
    w.polishReading(tagBox);
    assert.deepEqual([...tagBox.querySelectorAll('.theme-tag')].map(n => n.textContent), ['#곧게뻗은큰나무', '#현실을읽는감각의사람', '#남는것부터따지기']);
    assert.equal(tagBox.textContent, '#곧게뻗은큰나무 #현실을읽는감각의사람 #남는것부터따지기');
    // 12/16: 샘플을 닫고 돌아오면 서버를 다시 부르지 않고(로딩 없이) 받아 둔 미리보기를 그린다. 샘플 화면의 '닫기' 표시는 지운다.
    {
        let calls = 0;
        w.fetch = async () => { calls++; throw Error('Offline test'); };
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
    assert.equal(box.querySelector('.d-gate-head').textContent, '이어서 5개 풀이가 더 있어요');
    assert.equal(box.querySelector('.d-gate-toc'), null, '평생운세도 목차 없음');
    assert.ok(box.querySelector('section[data-paywall="free"]').classList.contains('d-crop'));
    assert.ok(doc.getElementById('sajuEvidence').classList.contains('hidden'), '원국표가 두 번 나오지 않게 위 카드 숨김');
    // 평생운세를 산 사람: '풀이 보기' 버튼이 그 자리에 보여야 한다(12/10 버튼이 사라지던 문제)
    w.eval(`currentUserId='u1'; serverUnlockedReports=[{report_key:'daewoon',report_title:'평생운세',report_content:'<p>본문</p>',created_at:'2026.12.10'}]; refreshReportEntrypoints();`);
    assert.ok(!box.classList.contains('hidden'), '산 사람: 평생운세 칸 보임');
    assert.equal([...box.querySelectorAll('button')].map(b => b.textContent)[0], '풀이 보기');
    assert.equal(box.querySelector('[data-preview-gate]'), null);
    console.log(`PASS: preview gate — ${Object.keys(FIXTURES).join(', ')}, lifetime, lifetime owner`);
    w.close();
})().catch(e => { console.error(e); process.exit(1); });
