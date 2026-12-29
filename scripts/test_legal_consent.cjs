// 12/29 가입 확인·구매 전 안내·약관 줄: index.html 원문으로 확인한다.
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const {JSDOM} = require('jsdom');
const html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const dom = new JSDOM(html);                       // 스크립트는 돌리지 않고 처음 화면만 본다
const $ = id => dom.window.document.getElementById(id);
assert.equal($('consentAge').checked, false, '미리 체크하지 않는다');
assert.equal($('consentTerms').checked, false);
assert.ok($('consentTermsRow').hidden, '약관이 공개되기 전에는 약관 줄이 없다');
assert.ok(dom.window.document.querySelector('.landing-footer [data-legal-links]').hidden);
// 복채로 풀이를 여는 버튼마다 안내가 붙는다
const note = '풀이를 열면 취소할 수 없어요.';
for (const id of ['btnSinnian', 'gunghapSubmitButton']) assert.ok($(id).nextElementSibling.textContent.includes(note), id);
for (const code of ['row.append(cta, finalSaleNote())', 'bar.append(btn, finalSaleNote())', 'end.append(head, cta, finalSaleNote())', 'box.append(head, cta, finalSaleNote())'])
    assert.ok(html.includes(code), code);
console.log('PASS: legal consent — unchecked by default, terms hidden until published, final-sale note at every purchase button');
