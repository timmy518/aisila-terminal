
    // 목록: Binance는 전 종목 요약을 한 번 받고 그 뒤로는 바뀐 종목만 스트림으로 받는다. Hyperliquid는 10초마다 전 종목을 다시 받는다
    function dvLoadBinance() {
        fetch(`${BN_REST}/ticker/24hr`).then((res) => res.json()).then((rows) => {
            rows.forEach((t) => { if (+t.quoteVolume > 0) { dvAdd('bn', t.symbol); Object.assign(dvSetPx('bn:' + t.symbol, t.lastPrice), { prev: +t.openPrice, vol: +t.quoteVolume }); } });
            dvDirty.list = true;
        }).catch((err) => console.warn(err));
        dvOpen('bnList', `${BN_WS}/market/stream?streams=!miniTicker@arr`, (m) => {
            (Array.isArray(m.data) ? m.data : []).forEach((d) => {
                dvAdd('bn', d.s);
                Object.assign(dvSetPx('bn:' + d.s, d.c), { prev: +d.o, vol: +d.q });
                if ('bn:' + d.s === dvKey()) dvDirty.stats = true;
            });
            dvDirty.list = true;
        });
    }
    async function dvPollHl() {
        for (const dex of HL_DEXES) {
            try {
                const res = await fetch(HL_REST, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(dex ? { type: 'metaAndAssetCtxs', dex } : { type: 'metaAndAssetCtxs' }) });
                const [meta, ctxs] = await res.json();
                meta.universe.forEach((u, i) => {
                    const c = ctxs[i];
                    if (u.isDelisted || !c || !c.markPx) return;
                    dvAdd('hl', u.name);
                    if ('hl:' + u.name !== dvKey()) Object.assign(dvSetPx('hl:' + u.name, c.markPx), { prev: +c.prevDayPx, vol: +c.dayNtlVlm });  // 고른 상품은 실시간 구독이 채운다
                });
            } catch (err) { console.warn(err); }
        }
        dvDirty.list = true;
    }
