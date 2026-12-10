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
        assert.equal(wrap.querySelector('.d-gate-cta .d-cta-label').textContent, '전체 풀이 열기');
        assert.match(wrap.querySelector('.d-gate-cta .d-cta-price').textContent, /^220 /);
        assert.equal(wrap.querySelector('.d-gate-seal').getAttribute('aria-hidden'), 'true');
        assert.ok(!wrap.textContent.includes('🔒'), `${key}: 자물쇠 이모지 없음`);
        assert.equal(free[free.length - 1].nextElementSibling, gates[0], `${key}: 버튼은 마지막 무료 칸 바로 아래`);
        const innerFade = free[free.length - 1].querySelector('[data-paywall-fade]');
        assert.equal(free[free.length - 1].classList.contains('d-fade'), !innerFade, `${key}: 마지막 무료 칸 흐림(안쪽 흐림이 있으면 그대로)`);
        free.slice(0, -1).forEach(s => assert.ok(!s.classList.contains('d-fade'), `${key}: 앞 무료 칸은 다 보임`));
        const toc = [...gates[0].querySelectorAll('.d-gate-toc li')];
        assert.ok(toc.length > 0 && toc.length <= 3, `${key}: 다음 칸은 3개까지만`);
        assert.match(gates[0].querySelector('.d-gate-head').textContent, /^이어서 \d+개 풀이가 더 있어요$/);
        const kids = [...gates[0].querySelector('.d-gate-sheet').children].map(e => e.className);
        assert.ok(kids.indexOf('d-gate-head') < kids.findIndex(c => c.includes('d-gate-cta')), `${key}: 안내 다음 버튼`);
        assert.ok(toc.every(li => li.querySelector('.d-gate-num').textContent && li.querySelector('.d-gate-title').textContent), `${key}: 번호·제목`);
        if (!process.argv[2] && key === 'career') { assert.deepEqual(toc.map(li => li.textContent), ['03셋', '04넷']); assert.equal(gates[0].querySelector('.d-gate-more'), null); }
        if (!process.argv[2] && key === 'study') assert.equal(toc[0].querySelector('.d-gate-num').textContent, '03');   // 들어오기 전 목차에서 무료 칸 다음부터
    }
    // 곧 열려요 상태: 버튼 대신 안내 글
    w.eval(`DALHA_SOON_REPORTS.add('career'); themePreviewCache.career.on_sale = false`);
    const soon = w.eval(`buildThemePreview('career')`);
    assert.equal(soon.querySelectorAll('.d-gate-cta').length, 0);
    assert.equal(soon.querySelector('[data-preview-gate] .lock-soon').textContent, '전체 풀이는 곧 열려요');
    console.log(`PASS: preview gate — ${Object.keys(FIXTURES).join(', ')}`);
    w.close();
})().catch(e => { console.error(e); process.exit(1); });
