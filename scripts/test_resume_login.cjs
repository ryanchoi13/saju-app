// 2027-01-02: 로그인해 둔 사람에게 로그인 화면이 잠깐이라도 보이지 않는지. 실제 계정·서버는 쓰지 않는다.
const {JSDOM, VirtualConsole} = require('jsdom');
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const css = fs.readFileSync(path.join(__dirname, '..', 'assets/landing.css'), 'utf8');
assert.match(css, /\.dalha-resuming #view-login-gate \{ display:none !important; \}/);
const wait = ms => new Promise(r => setTimeout(r, ms));
async function open({hint, reply}) {
    let calls = 0;
    const dom = new JSDOM(html, {url:'https://dalha.example/', runScripts:'dangerously', pretendToBeVisual:true, virtualConsole:new VirtualConsole(),
        beforeParse(w) {
            if (hint) w.localStorage.setItem('dalha_kakao_id', 'test');
            w.scrollTo = () => {}; w.alert = () => {}; w.Kakao = {isInitialized:() => true};
            w.fetch = async url => { if (!String(url).startsWith('/api/auth/session')) throw Error('offline'); return reply(++calls); };
        }});
    const w = dom.window, doc = w.document, root = doc.documentElement;
    const early = root.classList.contains('dalha-resuming');
    await new Promise(r => doc.readyState === 'complete' ? r() : w.addEventListener('load', r)); await wait(30);
    return {w, doc, early, resuming:() => root.classList.contains('dalha-resuming'), retry:doc.getElementById('resumeRetry')};
}
const status = code => ({ok:code < 400, status:code, json:async () => ({})});
const newUser = {ok:true, status:200, json:async () => ({status:'new_user', user_id:'user_test', coin_balance:0})};
(async () => {
    let p = await open({hint:true, reply:() => new Promise(() => {})});
    assert.ok(p.early && p.resuming(), '확인하는 동안 로그인 화면을 가린다'); assert.ok(p.retry.hidden);
    assert.equal(p.doc.querySelectorAll('.resume-stamps span path').length, 5, '오행 도장 다섯'); p.w.close();
    p = await open({hint:false, reply:() => status(401)});
    assert.ok(!p.early && !p.resuming(), '처음 온 사람은 바로 로그인 화면'); p.w.close();
    p = await open({hint:true, reply:() => status(401)});
    assert.ok(!p.resuming(), '로그인이 풀렸으면 로그인 화면'); assert.equal(p.w.localStorage.getItem('dalha_kakao_id'), null); p.w.close();
    p = await open({hint:true, reply:n => n === 1 ? status(503) : newUser});
    assert.ok(p.resuming() && !p.retry.hidden, '서버 오류는 다시 시도'); assert.ok(p.doc.getElementById('resumeView').classList.contains('is-failed'), '오류일 때는 도장을 멈춘다'); assert.equal(p.w.localStorage.getItem('dalha_kakao_id'), 'test');
    p.retry.click(); await wait(50);
    assert.ok(!p.resuming(), '다시 시도하면 넘어간다'); assert.ok(p.doc.getElementById('view-login-gate').classList.contains('hidden')); p.w.close();
    console.log('PASS: returning members never see the login screen; expired, first-time and error cases');
    process.exit(0);
})().catch(e => { console.error(e); process.exit(1); });
