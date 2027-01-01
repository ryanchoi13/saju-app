const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const run = async (extra = {}, reply = {on: true}) => {
  const calls = [], on = {}; let now = 1800000000000;
  const window = {...extra.window};
  const document = {referrer: 'https://search.naver.com/x?q=private', visibilityState: 'visible', addEventListener: (k, f) => { on[k] = f; }};
  class D extends Date { static now() { return now; } }
  const ctx = {window, document, URL, JSON, Uint8Array, Math, Set, Promise, Boolean, Date: D, crypto: globalThis.crypto,
    location: new URL(extra.url || 'https://dalha.kr/'), navigator: {webdriver: false}, matchMedia: () => ({matches: true}),
    fetch: (u, o) => { calls.push(JSON.parse(o.body)); return Promise.resolve({status: 200, json: async () => reply}); }};
  vm.runInNewContext(fs.readFileSync('assets/usage.js', 'utf8'), ctx);
  const settle = () => new Promise(r => setTimeout(r, 10));
  await settle();
  return {calls, window, document, on, settle, later: ms => { now += ms; }};
};
(async () => {
  const a = await run();
  assert.equal(a.calls.length, 1);
  assert.deepEqual(a.calls[0].props, {installed: true, from: 'search.naver.com'});   // 검색어는 보내지 않는다
  assert.match(a.calls[0].session, /^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  a.window.dalhaUsage('preview_open', {product: 'love'}, {once: true});
  a.window.dalhaUsage('preview_open', {product: 'love'}, {once: true});
  await a.settle(); assert.equal(a.calls.length, 2);
  // 켜 둔 앱을 다음 날 다시 열면 새 방문
  a.document.visibilityState = 'hidden'; a.on.visibilitychange(); a.later(86400000);
  a.document.visibilityState = 'visible'; a.on.visibilitychange(); await a.settle();
  assert.equal(a.calls.length, 3); assert.equal(a.calls[2].event, '$pageview'); assert.notEqual(a.calls[2].session, a.calls[0].session);
  // 잠깐 나갔다 오면 같은 방문
  a.document.visibilityState = 'hidden'; a.on.visibilitychange(); a.later(60000);
  a.document.visibilityState = 'visible'; a.on.visibilitychange(); await a.settle(); assert.equal(a.calls.length, 3);
  // 서버가 꺼져 있다고 하면 더 보내지 않는다
  const b = await run({}, {on: false}); b.window.dalhaUsage('login'); await b.settle(); assert.equal(b.calls.length, 1);
  const c = await run({window: {DALHA_DESIGN_SAMPLE: true}}); c.window.dalhaUsage('login'); await c.settle(); assert.equal(c.calls.length, 0);
  console.log('PASS: visit, once, next-day return, off switch, sample excluded');
})();
