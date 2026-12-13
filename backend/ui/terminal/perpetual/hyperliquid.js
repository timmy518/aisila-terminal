
    // Hyperliquid는 연결 하나에 구독을 넣고 뺀다: 고른 상품의 가격·호가·체결 (+ '주요' 테이프면 주요 상품들의 체결)
    function hlWant() {
        const want = new Set(), sub = (type, coin) => want.add(JSON.stringify({ type, coin }));
        if (dvItem.venue === 'hl') { sub('activeAssetCtx', dvItem.sym); sub('l2Book', dvItem.sym); sub('trades', dvItem.sym); }
        if (dvTapeMode === 'all') dvById.forEach((item) => { if (item.main && item.venue === 'hl') sub('trades', item.sym); });
        return want;
    }
    function hlSync() {
        const ws = dvSockets.hl;
        if (!ws || ws.readyState !== 1) return;
        const want = hlWant();
        want.forEach((k) => { if (!hlSubs.has(k)) ws.send(JSON.stringify({ method: 'subscribe', subscription: JSON.parse(k) })); });
        hlSubs.forEach((k) => { if (!want.has(k)) ws.send(JSON.stringify({ method: 'unsubscribe', subscription: JSON.parse(k) })); });
        hlSubs = want;
    }
    function dvOpenHl() {
        dvOpen('hl', HL_WS, (m) => {
            const d = m.data;
            if (m.channel === 'activeAssetCtx') {
                const c = d.ctx, key = 'hl:' + d.coin;
                Object.assign(dvSetPx(key, c.markPx || c.midPx), { prev: +c.prevDayPx, vol: +c.dayNtlVlm, mark: +c.markPx, index: +c.oraclePx, funding: +c.funding, oi: c.openInterest * c.markPx });
                dvDirty.list = true;
                if (key === dvKey()) dvDirty.stats = true;
            } else if (m.channel === 'l2Book') {
                if ('hl:' + d.coin === dvKey()) dvSetBook(d.levels[0].map((l) => [l.px, l.sz]), d.levels[1].map((l) => [l.px, l.sz]));
            } else if (m.channel === 'trades') {
                // 구독 직후에는 지난 체결이 묶여 온다. 다시 구독해도 같은 체결이 두 번 들어가지 않게 번호로 거른다
                d.slice().sort((a, b) => a.time - b.time).forEach((t) => {
                    if (dvSeen.has(t.tid)) return;
                    dvSeen.add(t.tid);
                    dvTrade('hl:' + t.coin, t.time, t.px, +t.sz, t.side === 'B');
                });
                if (dvSeen.size > 4000) dvSeen = new Set([...dvSeen].slice(-1000));
            }
        }, () => { hlSubs = new Set(); hlSync(); });
    }
