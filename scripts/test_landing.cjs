// Real page, offline resources, fake SDK only. Never accesses a real account.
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
(async () => {
    let loginCount = 0;
    const errors = [], logs = new VirtualConsole();
    logs.on('jsdomError', e => { if (e.type !== 'css parsing') errors.push(e); });
    const dom = new JSDOM(fs.readFileSync(path.join(root, 'index.html'), 'utf8'), {
        url:'https://dalha.example/', runScripts:'dangerously', resources:new Resources(),
        pretendToBeVisual:true, virtualConsole:logs,
        beforeParse(w) {
            w.scrollTo = () => {}; w.HTMLElement.prototype.scrollIntoView = () => {};
            w.fetch = async () => { throw Error('Offline test'); };
            w.alert = () => {};
            w.Kakao = {isInitialized:() => true, Auth:{login:() => loginCount++}};
        }
    });
    const w = dom.window, doc = w.document;
    try {
        await new Promise(resolve => w.addEventListener('load', resolve));
        const gate = doc.getElementById('view-login-gate');
        assert.equal(errors.length, 0, errors.map(e => e.message).join('\n'));
        assert.equal(gate.classList.contains('hidden'), false);
        assert.equal(gate.querySelectorAll('h1').length, 1);
        // 12/16 정오님: 사주 풀이 중심 첫 화면 — 제목, 3갈래 탭(나의 결 · 삶의 방향 · 일상의 힌트), 예시 표시
        assert.match(gate.querySelector('h1').textContent, /타고난 나의 결을 이해하고,\s*삶의 방향을 살피는 시간\./);
        const tabs = [...gate.querySelectorAll('.landing-tabs [role=tab]')];
        assert.deepEqual(tabs.map(t => t.textContent.trim()), ['나의 결', '삶의 방향', '일상의 힌트']);
        const visible = () => [...gate.querySelectorAll('.landing-panel')].filter(p => !p.hidden).map(p => p.id);
        assert.deepEqual(visible(), ['lpanel-self'], '처음엔 나의 결만');
        assert.equal(gate.querySelectorAll('.landing-bars li').length, 5, '오행 다섯 막대');
        tabs[1].click();
        assert.deepEqual(visible(), ['lpanel-flow']);
        assert.equal(tabs[1].getAttribute('aria-selected'), 'true');
        assert.equal(gate.querySelectorAll('.landing-cycles .is-now').length, 1, '지금 대운 하나 표시');
        tabs[2].dispatchEvent(new w.KeyboardEvent('keydown', {key:'ArrowRight', bubbles:true}));
        assert.deepEqual(visible(), ['lpanel-self'], '화살표로 다음 탭(끝에서 처음으로)');
        tabs[0].dispatchEvent(new w.KeyboardEvent('keydown', {key:'ArrowRight', bubbles:true}));
        assert.deepEqual(visible(), ['lpanel-flow']);
        assert.equal(gate.querySelectorAll('.landing-chip').length, 3, 'lucky colour chips');
        assert.deepEqual([...gate.querySelectorAll('.landing-dish-name')].map(n => n.textContent), ['비빔밥', '설렁탕', '제육볶음', '샐러드']);
        assert.deepEqual([...gate.querySelectorAll('#lpanel-day h2')].map(h => h.textContent), ['오늘 더하면 좋은 색', '오늘의 추천 메뉴'], '색과 메뉴는 위아래로 나눔');
        for (const dish of gate.querySelectorAll('.landing-dish i')) {
            const file = /url\((\/assets\/food-thumbnails-v1\/[^)]+)\)/.exec(dish.getAttribute('style'))[1];
            assert.ok(fs.existsSync(path.join(root, file)), '있는 음식 그림만: ' + file);
        }
        assert.equal(gate.querySelectorAll('.landing-dish').length, 4);
        assert.ok(!/달의 위상|초승달|보름달/.test(gate.textContent), '운의 흐름은 대운으로(달 위상 아님)');
        assert.ok(!/다이어트|칼로리|식단/.test(gate.textContent), 'landing must not promise removed diet/calorie features');
        assert.match(gate.querySelector('.landing-gift').textContent, /첫 가입 선물 복채 250/);
        assert.equal(gate.querySelector('#btnKakaoLogin').textContent.trim(), '카카오로 시작하기');
        assert.ok(!/생년월일을 입력|기본 정보를 입력/.test(gate.querySelector('.landing-hero').textContent));
        assert.match(gate.querySelector('.landing-footer').textContent, /정읍사/);
        assert.match(gate.querySelector('.landing-footer').textContent, /음양오행과 전통 명리학/);
        assert.ok(!gate.querySelector('.landing-footer').textContent.includes('전문적인 판단'));
        assert.match(doc.querySelector('#menuExplorerControls details').textContent, /건강·영양 판단은 전문가와 상의해 주세요/);
        assert.equal(gate.querySelector('.landing-example-label').textContent, '샘플', '예시임을 밝힘');
        assert.ok(!gate.textContent.includes('3초'));
        for (const link of gate.querySelectorAll('a[href^="#"]')) {
            assert.ok(doc.querySelector(link.getAttribute('href')), 'anchor target exists');
        }
        assert.equal(loginCount, 0, 'no unsolicited login');
        doc.getElementById('btnKakaoLogin').click();
        assert.equal(loginCount, 1, 'CTA invokes the existing Kakao login exactly once');
        const incomplete = {profile_complete:false};
        for (const account of [null, {}, {profile:{nickname:'별명'}}]) {
            w.updateKakaoProfileHelp(incomplete, account);
            assert.ok(doc.getElementById('btnKakaoProfile').classList.contains('hidden'));
            assert.equal(doc.getElementById('kakaoProfileHelp').hidden, false);
            assert.match(doc.getElementById('kakaoProfileNotice').textContent, /처음 한 번만/);
        }
        w.populateSajuForm({name:'테스트',gender:'male',birth_year:1992,birth_month:9,birth_day:21,
            calendar_type:'solar',profile_complete:false});
        assert.equal(doc.getElementById('inputName').value, '테스트');
        assert.equal(doc.getElementById('birthYearSelect').value, '1992');
        assert.equal(doc.getElementById('birthMonthSelect').value, '9');
        assert.equal(doc.getElementById('birthDaySelect').value, '21');
        w.updateKakaoProfileHelp({profile_complete:true});
        assert.equal(doc.getElementById('kakaoProfileHelp').hidden, true);
        console.log('PASS: landing one-page sheet, sample disclosure, anchors, login CTA, manual onboarding, real form population');
    } finally { w.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
