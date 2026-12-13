    $('rs-recent').onclick = (ev) => {
        if (ev.target.closest('[data-clear]')) { rsRecent = []; store.set('rsRecent', '[]'); rsRenderRecent(); return; }  // 목록만 지운다. 보고 있는 종목은 그대로
        const btn = ev.target.closest('[data-s]');
        if (btn) openResearch(btn.dataset.s);
    };
    chips('rs-feed-mode', [['news', '뉴스'], ['filings', '공시']], rsFeed, (v) => { rsFeed = v; store.set('rsFeed', v); rsRenderFeed(); });
    $('rs-opt-more').onclick = () => { opLoadFrom(rsSym); };
    function opLoadFrom(sym) {  // 리서치에서 보던 종목을 파생 탭의 옵션 보기로 연다
        if (sym !== opSym) { opSym = sym; store.set('opSym', sym); opData = null; opExp = 0; sim.legs = []; }
        showPage(PAGES.findIndex((p) => p.id === 'deriv'));
    }
    // 지도에서 종목 칸을 누르면 그 종목의 리서치 화면으로
    ['pmap', 'map-big'].forEach((id) => $(id).addEventListener('click', (ev) => {
        const tile = ev.target.closest('.mt');
        if (!tile || !tile.dataset.sym) return;
        if (id === 'map-big') toggleMap(false);
        openResearch(tile.dataset.sym);
    }));
