// 2027-01-02 정오님: 폰 뒤로 가기를 누르면 앱이 꺼지지 않고 바로 전 화면으로 간다.
// 열려 있는 화면(창·탭)마다 방문 기록을 하나씩 두고, 기록 깊이와 화면 수를 늘 같게 맞춘다.
// 새 창은 .modal-bg + hidden 규칙만 지키면 따로 등록하지 않아도 된다. 창 안에서 history 를 직접 건드리지 말 것.
(() => {
    const $ = id => document.getElementById(id);
    const shown = id => { const el = $(id); return !!el && !el.classList.contains('hidden'); };
    const depth = () => Number(history.state?.dalhaDepth) || 0;
    const CLOSERS = {
        archiveDetailModal: () => dismissReadingReport(), archiveListModal: () => closeArchiveListModal(),
        wardrobeAddModal: () => closeWardrobeAddWizard(), fashionV2Modal: () => closeFashionV2Modal(),
        datePickModal: () => closeDatePickModal(), gunghapModal: () => closeGunghapModal(),
        themeSelectModal: () => closeThemeSelectModal(), zodiacModal: () => closeZodiacModal(),
        tarotReadingModal: () => closeTarotReading(), talismanModal: () => closeTalismanModal(),
        chargeModal: () => closeChargeStore(), pgModal: () => closePgModal(),
        themeIntroModal: () => closeThemeIntro(), legalModal: () => closeLegalNotice(), withdrawModal: () => closeWithdrawDialog(),
    };
    let stack = [], layers = [], returning = null;
    // 지나온 탭. '나의 오늘'이 첫 화면이라 여기로 오면 비운다. 같은 탭은 한 번만 둔다.
    let trail = ['today'];
    const scrolls = {};

    function openLayers() {
        const open = [];
        if (!shown('view-login-gate')) trail.slice(1).forEach(tab => open.push(`tab:${tab}`));
        layers.forEach(l => { if (l.isOpen()) open.push(l.id); });
        return open;
    }
    function rewind(steps) {
        // history.go 는 나중에 끝난다. 끝날 때까지 기록을 더 건드리지 않는다.
        returning = setTimeout(() => { returning = null; sync(); }, 800);
        history.go(-steps);
    }
    function sync() {
        if (returning) return;
        const open = openLayers();
        stack = stack.filter(id => open.includes(id));
        open.forEach(id => { if (!stack.includes(id)) stack.push(id); });
        const now = depth();
        for (let d = now + 1; d <= stack.length; d++) history.pushState({dalhaDepth: d}, '', location.href);
        if (now > stack.length) rewind(now - stack.length);
    }
    function closeLayer(id) {
        if (id.startsWith('tab:')) {
            trail = trail.filter(tab => `tab:${tab}` !== id);
            const back = trail[trail.length - 1], top = scrolls[back] || 0;
            switchTab(back);
            window.scrollTo(0, top);
        } else layers.find(l => l.id === id)?.close();
    }
    function onPop() {
        if (returning) { clearTimeout(returning); returning = null; sync(); return; }
        stack.slice(depth()).reverse().forEach(closeLayer);
        sync();
    }

    window.dalhaNav = {
        leaveTab() { scrolls[trail[trail.length - 1]] = window.scrollY; },
        tab(id) {
            if (trail[trail.length - 1] === id) return;
            trail = id === 'today' ? ['today'] : [...trail.filter(tab => tab !== id), id];
            queueMicrotask(sync);
        },
    };

    document.addEventListener('DOMContentLoaded', () => {
        layers = [
            {id: 'sajuEdit', el: $('onboardingInputView'), isOpen: () => shown('onboardingInputView') && $('onboardingInputView').classList.contains('is-edit'), close: () => closeSajuEditForm()},
            {id: 'dailySheet', el: $('dc3Sheet'), isOpen: () => !!$('dc3Sheet')?.classList.contains('is-open'), close: () => closeDailySheet()},
            ...[...document.querySelectorAll('.modal-bg[id]')].map(el => ({id: el.id, el, isOpen: () => shown(el.id),
                close: CLOSERS[el.id] || (() => el.classList.add('hidden'))})),
            // 샘플은 보던 미리보기 위에 겹친 화면이라 한 번 뒤로 가면 미리보기로 돌아간다
            {id: 'sample', isOpen: () => shown('archiveDetailModal') && !!sampleReturnKey, close: () => dismissReadingReport()},
        ];
        const observer = new MutationObserver(sync);
        layers.forEach(l => l.el && observer.observe(l.el, {attributes: true, attributeFilter: ['class', 'data-sample']}));
        if ('scrollRestoration' in history) history.scrollRestoration = 'manual';
        history.replaceState(null, '', location.href);   // 새로고침 뒤에는 열린 창이 없다
        window.addEventListener('popstate', onPop);
        sync();
    });
})();
