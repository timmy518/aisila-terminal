    function flash(el, up) {
        el.classList.remove('flash-up', 'flash-down');
        void el.offsetWidth;  // 같은 방향이 연달아 와도 애니메이션이 다시 돌게 한다
        el.classList.add(up ? 'flash-up' : 'flash-down');
    }

    async function loadQuotes() {
        const data = await getJSON('/api/mkt/quotes?tf=' + marketTf);
        asOf('mk-live', data.ts);
        const rows = data.groups.flatMap((g) => g.rows);
        const before = new Map([...rowData].map(([sym, r]) => [sym, r]));
        rows.forEach((r) => {
            const tick = live.get(r.sym);
            if (tick && tick.at > data.ts * 1000) r.price = tick.price;  // 스트림 값이 더 최신이면 그대로 둔다
            rowData.set(r.sym, r);
        });
        renderMarkets(data.groups);
        renderTicker(rows);
        rows.forEach((r) => {
            const old = before.get(r.sym);
            if (old && fmtPrice(old) !== fmtPrice(r)) flash(marketNodes.get(r.sym).children[2], r.price > old.price);
        });
        if (data.ts) { const t = new Date(data.ts * 1000); $('updated').textContent = `시세 갱신 ${hhmm(t)}:${pad(t.getSeconds())}`; }
        const streamed = rows.map((r) => r.sym).filter((sym) => !sym.endsWith('-USD'));  // 크립토는 바이낸스가 맡는다
        if (!stockWs) connectStocks(streamed);
        else if (!streamBase.length) { streamBase = streamed; if (stockWs.readyState === 1) stockWs.send(JSON.stringify({ subscribe: streamed })); }  // 차트가 먼저 스트림을 연 경우
    }
