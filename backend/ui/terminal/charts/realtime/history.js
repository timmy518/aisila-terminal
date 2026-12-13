    async function cryptoHistory(feed, iv, tf) {
        let rows = null;
        if (feed.kind === 'hl') {
            const res = await fetch(HL_REST, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ type: 'candleSnapshot', req: { coin: feed.sym, interval: iv, startTime: Date.now() - 1000 * TF_SEC[tf] * 1000, endTime: Date.now() } }) });
            if (res.ok) rows = (await res.json()).map((x) => [x.t / 1000, +x.o, +x.h, +x.l, +x.c, +x.v]);
        } else {
            const hosts = feed.kind === 'bnf' ? [`${BN_REST}/klines`] : ['https://api.binance.com/api/v3/klines', 'https://data-api.binance.vision/api/v3/klines'];
            for (const host of hosts) { try { rows = (await getJSON(`${host}?symbol=${encodeURIComponent(feed.sym)}&interval=${iv}&limit=1000`)).map((x) => [x[0] / 1000, +x[1], +x[2], +x[3], +x[4], +x[5]]); break; } catch (e) { /* 다음 주소로 */ } }
        }
        return rows;
    }
