// 이용 기록(2027-01-01). 무엇을 보낼 수 있는지는 서버 usage_log.py 의 표가 정한다.
// 이름·생년월일·풀이 내용은 넣지 않는다. 기록이 실패해도 화면은 그대로다.
(() => {
    const IDLE = 30 * 60 * 1000;
    let session = null, last = 0, chain = Promise.resolve(), off = Boolean(window.DALHA_DESIGN_SAMPLE) || navigator.webdriver === true
        || location.pathname.startsWith('/design/');
    const seen = new Set();
    // 시간 순서가 들어 있는 번호(UUID v7): PostHog 가 한 번의 방문을 묶는 데 쓴다.
    const newSession = () => {
        const b = crypto.getRandomValues(new Uint8Array(16));
        let t = Date.now();
        for (let i = 5; i >= 0; i--) { b[i] = t % 256; t = Math.floor(t / 256); }
        b[6] = (b[6] & 15) | 112; b[8] = (b[8] & 63) | 128;
        const h = [...b].map(x => x.toString(16).padStart(2, '0')).join('');
        return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
    };
    const post = (event, props) => {
        const body = JSON.stringify({event, props, session});
        // 첫 기록이 방문 번호를 받아 온 뒤에 다음 것을 보낸다.
        chain = chain.then(() => off ? null : fetch('/api/usage', {method:'POST', headers:{'Content-Type':'application/json'}, body, keepalive:true}))
            .then(r => { if (r && r.status === 200) return r.json().then(d => { if (d.on === false) off = true; }); })
            .catch(() => {});
    };
    const visit = () => {
        let from = '';
        try { from = document.referrer ? new URL(document.referrer).hostname : ''; } catch (_) {}
        const props = {installed: matchMedia('(display-mode: standalone)').matches || navigator.standalone === true};
        if (from && from !== location.hostname) props.from = from;
        post('$pageview', props);
    };
    // 앱을 켜 둔 채 다음 날 다시 열어도 새 방문으로 센다.
    const wake = () => {
        if (!session || Date.now() - last > IDLE) { session = newSession(); seen.clear(); last = Date.now(); visit(); }
        last = Date.now();
    };
    window.dalhaUsage = (event, props = {}, {once = false} = {}) => {
        if (off) return;
        try {
            wake();
            const key = event + JSON.stringify(props);
            if (once && seen.has(key)) return;
            seen.add(key);
            post(event, props);
        } catch (_) {}
    };
    if (off) return;
    const start = () => { try { if (document.visibilityState === 'visible') wake(); } catch (_) {} };
    document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden' && session) last = Date.now(); else start(); });
    start();
})();
