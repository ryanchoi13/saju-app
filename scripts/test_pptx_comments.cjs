// 11/16 슬라이드 코멘트: 마이페이지 목록·보관함 팝업·약관 칸, 테마운 소개 팝업, 풀이 근거 표시, 평생운세 목차, 용어
const {JSDOM}=require('jsdom');
const fs=require('node:fs'), vm=require('node:vm'), assert=require('node:assert/strict');
const html=fs.readFileSync('index.html','utf8');
const dom=new JSDOM(html,{url:'https://dalha.example',runScripts:'outside-only'});
const w=dom.window, ctx=dom.getInternalVMContext(), doc=w.document;
w.scrollTo=()=>{}; w.alert=()=>{}; w.Element.prototype.scrollIntoView=()=>{};
for(const s of doc.querySelectorAll('script:not([src])')) vm.runInContext(s.textContent,ctx);
const $=id=>doc.getElementById(id);
const hidden=id=>$(id).classList.contains('hidden');
(async()=>{
    // 2027-01-01 새 나의 달하: 이름·생년·'사주 정보 수정'은 맨 위, 보관함 한 줄, 계정·약관 묶음(묶음 이름 + 줄)
    const titles=[...doc.querySelectorAll('#view-mypage .d27-group-title')].map(e=>e.textContent);
    assert.deepEqual(titles,['계정','약관 및 정책']);
    assert.ok(doc.querySelector('#view-mypage .d27-my-head').textContent.includes('사주 정보 수정'));
    assert.equal(doc.querySelectorAll('#view-mypage .d27-group').length,3);
    for(const box of doc.querySelectorAll('#view-mypage .d27-group[aria-labelledby]')) assert.ok(box.querySelectorAll('.d27-row').length>=2);
    const account=[...doc.querySelectorAll('#myAccountHeading ~ .d27-rows .d27-row')].filter(b=>!b.closest('li').hidden).map(b=>b.textContent.trim());
    assert.deepEqual(account,['로그아웃','회원 탈퇴']);
    assert.ok(doc.getElementById('testerResetRow').hidden);   // 12/10 '처음으로 만들기'는 테스트 계정에만 보인다
    assert.equal(doc.querySelector('#view-mypage details'),null);   // 펼침 방식은 없다

    // 감명서 보관함은 팝업
    assert.ok(hidden('archiveListModal'));
    assert.match($('reportArchiveToggle').getAttribute('onclick'),/openArchiveListModal/); w.openArchiveListModal();
    assert.ok(!hidden('archiveListModal'));
    assert.ok($('archiveListModal').contains($('unlockedArchiveList')));
    w.closeArchiveListModal(); assert.ok(hidden('archiveListModal'));

    // 약관·개인정보처리방침: 준비 중 안내
    for(const name of ['개인정보처리방침','이용약관']){
        const row=[...doc.querySelectorAll('#myLegalHeading ~ .d27-rows .d27-row')].find(b=>b.textContent.includes(name));
        assert.match(row.textContent,/준비 중/);
        assert.match(row.getAttribute('onclick'),new RegExp(`openLegalNotice\\('${name}'\\)`)); w.openLegalNotice(name);
        assert.ok(!hidden('legalModal'));
        assert.equal($('legalModalTitle').textContent,name);
        assert.match($('legalModal').textContent,/준비 중이에요/);
        w.closeLegalNotice(); assert.ok(hidden('legalModal'));
    }

    // 테마운(안 산 풀이): 12/10 정오님 — 목차 화면 → '풀이 보기' 두 단계를 없애고 누르면 바로 미리보기를 불러온다
    let previewed=[]; w.fetch=async(url,opts)=>{previewed.push(JSON.parse(opts.body).report_key);throw Error('stop');};
    vm.runInContext('currentUserId="u1"',ctx);
    assert.match(doc.querySelector('[data-concern-choice="wealth"]').getAttribute('onclick'),/openThemeIntro\('wealth'\)/);
    w.openThemeIntro('wealth');
    assert.ok(hidden('themeIntroModal'));
    assert.ok(!hidden('archiveDetailModal'));
    assert.equal($('archiveModalTitle').textContent,'평생 재물운');
    assert.equal($('archiveModalBody').querySelector('button.reading-primary'), null);   // 중간 '풀이 보기' 버튼 없음
    assert.ok(previewed.includes('wealth'));                                              // 바로 미리보기 요청
    assert.ok(doc.querySelector('#concern-wealth').classList.contains('hidden'));     // 12/16: 목록 아래 소개 칸은 펼치지 않음(전체 화면만)
    assert.equal($('archiveDetailModal').dataset.themeIntro,'true');
    await new Promise(r=>setTimeout(r,0));
    w.dismissReadingReport();

    // 이미 산 풀이: 누르면 바로 본문
    vm.runInContext('serverUnlockedReports=[{report_key:"wealth",report_title:"재물운",report_content:"<h3>본문 시작</h3>"}]',ctx);
    w.openThemeIntro('wealth');
    assert.ok(hidden('themeIntroModal'));
    assert.ok(!hidden('archiveDetailModal'));
    assert.match($('archiveModalBody').textContent,/본문 시작/);
    assert.equal($('archiveDetailModal').dataset.themeIntro,undefined);
    assert.match(fs.readFileSync('assets/brand-2026/refine.css','utf8'),/data-theme-intro="true"\] \.reading-modal-actions \{ display:none/);
    vm.runInContext('serverUnlockedReports=[]',ctx);

    // 나의 사주: 용어, 풀이 근거 ▼▲, 평생운세 번호 목차, 정보 수정 버튼 상자
    // 2027-01-01 시안(Saju-Mine): '나의 원국(原局)' · '오행(五行) 구성' 두 칸, 정보 수정은 머리 회색 줄의 글자 버튼
    assert.match($('saju-basic').textContent,/나의 원국\(原局\)[\s\S]*오행\(五行\) 구성/);
    assert.doesNotMatch($('saju-basic').textContent,/여덟 글자/);
    assert.ok(doc.querySelector('#sajuEvidence .pc-basis > summary .fold-caret'));
    assert.ok(doc.querySelector('.s27-head .reading-edit-btn'));
    const nums=[...doc.querySelectorAll('#daewoonTeaserBox .toc-num')].map(e=>e.textContent);
    assert.deepEqual(nums,['01','02','03','04','05','06','07']);
    const css=fs.readFileSync('assets/brand-2026/refine.css','utf8');
    assert.match(css,/details\[open\] > summary > \.fold-caret/);
    assert.match(css,/\[data-current-cycle="true"\][\s\S]{0,120}border:0!important/);
    assert.match(css,/#archiveModalBody details > summary::after/);   // 풀이 팝업 접이식 칸: 평면 + ▼▲
    assert.match(css,/body #archiveModalBody details,[\s\S]{0,260}border-radius:0!important/);
    process.exit(0);
})().catch(e=>{console.error(e);process.exit(1)});
