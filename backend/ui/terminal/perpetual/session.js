    function dvSelect(item) {
        if (!item) return;
        dvItem = item; dvSelAt = Date.now(); dvOiAt = 0;
        store.set('dvPick', item.id);
        dvBook = null; dvTrades = [];
        Object.assign(dvDirty, { list: true, book: true, tape: true, stats: true });
        dvListAt = 0;
        if (onPage('perp')) dvOpenSel();
    }
    function dvStart() {
        if (dvWanted.hl) return;
        dvSelAt = Date.now(); dvHlAt = Date.now();
        dvLoadBinance(); dvPollHl(); dvOpenHl(); dvOpenAll(); dvOpenSel(); dvOpenLiq();
    }
    function dvStop() {
        Object.keys(dvWanted).forEach(dvClose);
        hlSubs = new Set();
    }
    function dvWatch() {
        if (!onPage('perp')) return;
        const now = Date.now();
        if (now - dvOiAt > 30000) { dvOiAt = now; dvLoadOi(); }
        if (now - dvHlAt > 10000) { dvHlAt = now; dvPollHl(); }
        if (now - dvLiqAt > 5000) { dvLiqAt = now; dvDirty.liq = true; }  // 5분 합계가 흘러가게
        dvDirty.stats = dvDirty.book = true;  // 펀딩 남은 시간과 연결 상태 표시
    }
