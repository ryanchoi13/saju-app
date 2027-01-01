// URL-scoped alternatives; never persist a theme across comparison addresses.
(() => {
  const match = location.pathname.match(/^\/design\/(clear|moonlight)\/?$/);
  document.documentElement.dataset.design = 'journal';
  window.DALHA_DESIGN_SAMPLE = Boolean(match && new URLSearchParams(location.search).get('sample') === '1');
  if (match) {
    const robots = document.createElement('meta');
    robots.name = 'robots'; robots.content = 'noindex, nofollow'; document.head.append(robots);
  }
  if (!window.DALHA_DESIGN_SAMPLE) return;
  // A public, fictional preview has its own transient state; it cannot touch a real account.
  const data = new Map();
  Object.defineProperty(window, 'localStorage', {value:{
    getItem:key => data.get(String(key)) ?? null,
    setItem:(key,value) => data.set(String(key),String(value)),
    removeItem:key => data.delete(String(key)), clear:() => data.clear(),
    key:index => [...data.keys()][index] ?? null, get length() { return data.size; }
  }});
  // 2027-01-01: 같은 주소의 그림 파일(/assets/ 아래, 읽기만)은 받는다 — 예시 홈의 코디 그림(dalha-looks)을 그리려면 필요. 나머지 서버 요청은 막는다.
  const realFetch = window.fetch.bind(window);
  window.fetch = async (input, init) => {
    const url = new URL(typeof input === 'string' ? input : input?.url || '', location.href);
    const method = String(init?.method || (typeof input === 'object' && input?.method) || 'GET').toUpperCase();
    if (url.origin === location.origin && url.pathname.startsWith('/assets/') && method === 'GET') return realFetch(input, init);
    throw new Error('디자인 예시에서는 서버 요청을 보내지 않습니다.');
  };
})();
