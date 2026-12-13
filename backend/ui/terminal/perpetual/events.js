    chips('dv-tape-mode', [['one', '선택 상품'], ['all', '주요']], dvTapeMode, (v) => {
        dvTapeMode = v; store.set('dvTapeMode', v);
        dvAll = []; dvDirty.tape = true;
        if (onPage('perp')) { dvOpenAll(); hlSync(); }
    });
    setInterval(() => {
        if (!onPage('perp')) return;
        if (dvDirty.book) { dvDirty.book = false; dvRenderBook(); }
        if (dvDirty.tape) { dvDirty.tape = false; dvRenderTape(); }
        if (dvDirty.stats) { dvDirty.stats = false; dvRenderStats(); }
        if (dvDirty.liq) { dvDirty.liq = false; dvRenderLiq(); }
        if (dvDirty.list && Date.now() - dvListAt > 1000) { dvDirty.list = false; dvListAt = Date.now(); dvRenderList(); }
    }, 150);
    setInterval(dvWatch, 1000);
    chips('dv-liq-mode', [['all', '전체 종목'], ['one', '선택 상품']], dvLiqMode, (v) => { dvLiqMode = v; store.set('dvLiqMode', v); dvDirty.liq = true; });
    $('dv-liq').onclick = (ev) => { const row = ev.target.closest('[data-k]'); if (row && dvById.get(row.dataset.k)) dvSelect(dvById.get(row.dataset.k)); };
