
    // 스트림에서 가격이 들어오면 일단 모아두고, 화면 반영은 renderLive가 묶어서 한다
    function onTick(sym, price) {
        live.set(sym, { price, at: Date.now() });
        liveDirty.add(sym);
    }

    function renderLive() {
        if (document.hidden) return;
        liveDirty.forEach((sym) => {
            const r = rowData.get(sym);
            if (!r) return;
            const oldText = fmtPrice(r), up = live.get(sym).price > r.price;
            r.price = live.get(sym).price;
            const text = fmtPrice(r), chg = fmtChange(r);
            if (text === oldText) return;
            const row = marketNodes.get(sym);
            if (row) {
                row.children[2].textContent = text;
                row.children[3].textContent = chg.text;
                row.children[3].className = 'pc ' + chg.cls;
                flash(row.children[2], up);
            }
            (tickerNodes.get(sym) || []).forEach((el) => {
                el.children[1].textContent = text;
                el.children[2].textContent = chg.text;
                el.children[2].className = chg.cls;
            });
        });
        liveDirty.clear();
        renderTape();
    }
