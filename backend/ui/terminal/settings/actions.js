    function runShortcut(action) {
        if (action.startsWith('tab:')) return showPage(PAGES.findIndex((p) => p.id === action.slice(4)));
        if (action === 'prev') return stepTop(-1);
        if (action === 'next') return stepTop(1);
        if (action === 'settings') return toggleSettings($('set-overlay').hidden);
        if (action === 'pop') return popOut();
        if (action === 'full') return $('btn-full').click();
        if (action === 'theme') return $('btn-theme').click();
        if (action === 'orig') return $('nw-orig').click();
        if (action === 'watch') return toggleSettings(true, 'watch');
        if (action === 'search') {
            const box = { news: 'nw-q', research: 'rs-q', perp: 'dv-q', deriv: 'op-q', charts: 'ch-symbols' }[PAGES[pageIdx].id];
            if (box && $(box)) { if (box === 'ch-symbols') $('ch-editor').hidden = false; $(box).focus(); $(box).select(); }
            else { showPage(PAGES.findIndex((p) => p.id === 'news')); $('nw-q').focus(); }
        }
    }

    function setTheme(theme) {
        document.documentElement.dataset.theme = theme;
        $('btn-theme').textContent = theme.toUpperCase();
        store.set('theme', theme);
        try { $('cashflow-frame').contentDocument.documentElement.dataset.theme = theme; } catch {}  // 현금흐름 탭도 같은 테마로 (아직 안 열었으면 건너뛴다)
    }
    $('cashflow-frame').addEventListener('load', () => setTheme(document.documentElement.dataset.theme));
    $('btn-theme').onclick = () => setTheme(document.documentElement.dataset.theme === 'ice' ? 'amber' : 'ice');
    $('btn-full').onclick = () => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
