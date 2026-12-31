/* 앱 시작 화면. 설치형 앱으로 켰을 때(또는 ?splash=1) 한 번만, SHOW_MS(3초) 동안 보여 준다.
   위는 달하(이름·문구·도장), 아래는 지금 절기(그림·이름·한 줄). (2026-12-31 정오님 확정)
   확인용: ?splash=1&day=2027-02-04 처럼 날짜를 주면 그날 절기로 보인다. */
(function () {
  var SHOW_MS = 3000;   // 시작 화면 보이는 시간(ms). 여기 숫자만 바꾸면 된다.
  var el = document.getElementById('dalhaSplash');
  if (!el) return;
  var forced = /[?&]splash=1\b/.test(location.search);
  var standalone = (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone === true;
  var seen = false;
  try { seen = sessionStorage.getItem('dalhaSplashSeen') === '1'; } catch (e) {}
  if (!(forced || (standalone && !seen))) { el.parentNode.removeChild(el); return; }
  try { sessionStorage.setItem('dalhaSplashSeen', '1'); } catch (e) {}

  // 한 해의 순서대로(1월 소한 → 12월 동지, 한 달에 둘). [이름, 한자, 그림, 그림 바탕색, 한 줄]
  // 절기는 보름쯤 이어지므로 "~날"이 아니라 "~때"로 쓴다.
  var TERMS = [
    ['소한', '小寒', '23-sohan', '#f9f5f0', '추위가 깊어지고, 고드름이 어는 때예요'],
    ['대한', '大寒', '24-daehan', '#f9f6ee', '겨울이 저물고, 봄을 기다리는 때예요'],
    ['입춘', '立春', '01-ipchun', '#fbf7ee', '봄이 시작되고, 꽃눈이 맺히는 때예요'],
    ['우수', '雨水', '02-usu', '#faf6f1', '눈이 비로 바뀌고, 새싹이 돋는 때예요'],
    ['경칩', '驚蟄', '03-gyeongchip', '#fbf8f0', '땅이 풀리고, 개구리가 깨어나는 때예요'],
    ['춘분', '春分', '04-chunbun', '#fcf6ed', '낮과 밤이 같아지고, 꽃이 피는 때예요'],
    ['청명', '淸明', '05-cheongmyeong', '#fbf8f0', '하늘이 맑아지고, 버들잎이 돋는 때예요'],
    ['곡우', '穀雨', '06-gogu', '#f9f5ee', '봄비가 내리고, 농사가 시작되는 때예요'],
    ['입하', '立夏', '07-ipha', '#fbf8f2', '여름이 시작되고, 딸기가 익는 때예요'],
    ['소만', '小滿', '08-soman', '#faf6f1', '햇볕이 넉넉하고, 보리가 익어 가는 때예요'],
    ['망종', '芒種', '09-mangjong', '#f9f6ee', '보리를 거두고, 모를 심는 때예요'],
    ['하지', '夏至', '10-haji', '#fbf8f0', '낮이 가장 길고, 감자를 캐는 때예요'],
    ['소서', '小暑', '11-soseo', '#fbf8f0', '더위가 시작되고, 연꽃이 피는 때예요'],
    ['대서', '大暑', '12-daeseo', '#fefaf2', '가장 덥고, 그늘이 반가운 때예요'],
    ['입추', '立秋', '13-ipchu', '#fdf9ef', '가을이 시작되고, 벼가 익어 가는 때예요'],
    ['처서', '處暑', '14-cheoseo', '#f8f4ec', '더위가 물러가고, 바람이 선선해지는 때예요'],
    ['백로', '白露', '15-baengno', '#faf6f1', '아침이 맑아지고, 이슬이 맺히는 때예요'],
    ['추분', '秋分', '16-chubun', '#faf7ef', '낮과 밤이 같아지고, 곡식을 거두는 때예요'],
    ['한로', '寒露', '17-hallo', '#fdf9f1', '찬 이슬이 내리고, 단풍이 드는 때예요'],
    ['상강', '霜降', '18-sanggang', '#fbf8f0', '서리가 내리고, 감이 익는 때예요'],
    ['입동', '立冬', '19-ipdong', '#faf6f1', '겨울이 시작되고, 김장을 하는 때예요'],
    ['소설', '小雪', '20-soseol', '#f9f5f0', '첫눈이 내리고, 겨울이 깊어 가는 때예요'],
    ['대설', '大雪', '21-daeseol', '#fbf8f0', '눈이 많이 내리고, 온 세상이 하얘지는 때예요'],
    ['동지', '冬至', '22-dongji', '#faf7ef', '밤이 가장 길고, 팥죽을 먹는 때예요']
  ];
  // 절기가 드는 날(한국 시간). 켜자마자 떠야 해서 서버에 묻지 않고 표로 둔다. 2040년 뒤는 4년 전 표를 쓴다.
  // backend/tests/test_splash_terms.py 가 만세력(lunar_python)과 맞는지 본다.
  var DAYS = {
    2026: [5,20,4,19,5,20,5,20,5,21,6,21,7,23,7,23,7,23,8,23,7,22,7,22],
    2027: [5,20,4,19,6,21,5,20,6,21,6,21,7,23,8,23,8,23,8,24,8,22,7,22],
    2028: [6,20,4,19,5,20,4,19,5,20,5,21,6,22,7,22,7,22,8,23,7,22,6,21],
    2029: [5,20,3,18,5,20,4,20,5,21,5,21,7,22,7,23,7,23,8,23,7,22,7,21],
    2030: [5,20,4,18,5,20,5,20,5,21,5,21,7,23,7,23,7,23,8,23,7,22,7,22],
    2031: [5,20,4,19,6,21,5,20,6,21,6,21,7,23,8,23,8,23,8,23,8,22,7,22],
    2032: [6,20,4,19,5,20,4,19,5,20,5,21,6,22,7,22,7,22,8,23,7,22,6,21],
    2033: [5,20,3,18,5,20,4,20,5,21,5,21,7,22,7,23,7,23,8,23,7,22,7,21],
    2034: [5,20,4,18,5,20,5,20,5,21,5,21,7,23,7,23,7,23,8,23,7,22,7,22],
    2035: [5,20,4,19,6,21,5,20,6,21,6,21,7,23,8,23,8,23,8,23,7,22,7,22],
    2036: [6,20,4,19,5,20,4,19,5,20,5,21,6,22,7,22,7,22,8,23,7,22,6,21],
    2037: [5,20,3,18,5,20,4,20,5,21,5,21,7,22,7,23,7,23,8,23,7,22,7,21],
    2038: [5,20,4,18,5,20,5,20,5,21,5,21,7,23,7,23,7,23,8,23,7,22,7,22],
    2039: [5,20,4,19,6,21,5,20,6,21,6,21,7,23,8,23,8,23,8,23,7,22,7,22],
    2040: [6,20,4,19,5,20,4,19,5,20,5,21,6,22,7,22,7,22,8,23,7,22,6,21]
  };
  function currentTerm(y, m, d) {
    while (!DAYS[y] && y > 2040) y -= 4;
    var row = DAYS[y] || DAYS[2026], i = (m - 1) * 2;
    if (d >= row[i + 1]) i += 1; else if (d < row[i]) i -= 1;
    return TERMS[(i + 24) % 24];                                       // 1월 소한 전이면 지난해 동지
  }

  var kst = new Date(Date.now() + 9 * 3600000);                         // 한국 날짜
  var ymd = [kst.getUTCFullYear(), kst.getUTCMonth() + 1, kst.getUTCDate()];
  var asked = forced && /[?&]day=(\d{4})-(\d{2})-(\d{2})\b/.exec(location.search);
  if (asked) ymd = [+asked[1], +asked[2], +asked[3]];
  var term = currentTerm(ymd[0], ymd[1], ymd[2]);

  el.style.background = term[3];
  el.querySelector('.sp-term').textContent = '지금은 ' + term[0];
  var hanja = document.createElement('i'); hanja.textContent = term[1];
  el.querySelector('.sp-term').appendChild(hanja);
  el.querySelector('.sp-line').textContent = term[4];
  var art = el.querySelector('.sp-art');
  art.addEventListener('load', function () { art.classList.add('in'); });   // 그림이 늦거나 안 와도 글자는 먼저 보인다
  art.src = '/assets/season/jeolgi/' + term[2] + '.webp';

  var meta = document.querySelector('meta[name="theme-color"]'), prev = meta && meta.getAttribute('content');
  if (meta) meta.setAttribute('content', term[3]);
  el.classList.add('on');

  var closed = false;
  function close() {
    if (closed) return; closed = true;
    if (meta && prev) meta.setAttribute('content', prev);
    el.classList.add('out');
    setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 400);
  }
  el.addEventListener('click', close);
  setTimeout(close, SHOW_MS);
})();
