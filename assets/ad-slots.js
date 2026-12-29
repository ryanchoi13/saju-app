// 노출광고 자리 (2026-12-08). 자리만 만들어 두고 모두 꺼 둔다.
// 켤 때: 아래 SLOTS 에서 true 로 바꾸고, 광고 서비스 코드는 fill() 안에 붙인다.
// 자리 확인: 주소 끝에 ?ads=preview 를 붙이면 다섯 자리가 실제 크기의 예시 광고로 보인다(저장되지 않음).
// 유료 풀이 화면·결제·사주 입력·첫 화면·부적에는 자리를 두지 않는다.
(function () {
    const SLOTS = {
        'home-menu': false,    // ① 홈 · '오늘 뭐 먹지' 아래
        'home-bottom': false,  // ② 홈 맨 아래
        'daily-sheet': false,  // ③ 오늘의 운세 자세히 보기 끝
        'theme-list': false,   // ④ 테마운 목록 끝
        'my-bottom': false,    // ⑤ 마이페이지 끝
    };
    let preview = false;
    try { preview = new URLSearchParams(location.search).get('ads') === 'preview'; } catch (e) { preview = false; }

    function fill(el) {
        // 광고 서비스(애드센스·애드핏 등)를 붙일 곳. 지금은 비워 둔다.
        if (preview) {
            const unit = el.querySelector('.dalha-ad-unit');
            if (unit && !unit.childElementCount) {   // 모바일 띠 광고 표준 크기 320×100. 상표 없는 예시
                const box = document.createElement('div'), pic = document.createElement('i'), text = document.createElement('span');
                const title = document.createElement('strong'), note = document.createElement('small');
                box.className = 'dalha-ad-sample';
                title.textContent = '광고 예시';
                note.textContent = unit.dataset.adNote || '';
                text.append(title, note); box.append(pic, text); unit.append(box);
            }
        }
    }

    function apply() {
        document.querySelectorAll('[data-ad-slot]').forEach(el => {
            const on = preview || SLOTS[el.dataset.adSlot] === true;
            el.hidden = !on;
            el.classList.toggle('is-preview', preview);
            if (on) fill(el);
        });
    }

    window.dalhaAdSlots = {slots: SLOTS, apply};
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', apply);
    else apply();
})();
