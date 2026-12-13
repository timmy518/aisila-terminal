
    // Binance는 연결한 뒤의 체결만 주므로 직전 체결 40건을 따로 받아 테이프를 채운다
    async function dvBackfill(sym, key) {
        try {
            const rows = await (await fetch(`${BN_REST}/aggTrades?symbol=${sym}&limit=40`)).json();
            if (key !== dvKey() || !Array.isArray(rows)) return;
            const oldest = dvTrades.length ? dvTrades[dvTrades.length - 1].time : Infinity;
            rows.reverse().forEach((r) => { if (r.T < oldest) dvTrades.push({ key, time: r.T, px: r.p, sz: +r.q, buy: !r.m, usd: r.p * r.q }); });
            if (dvTrades.length) Object.assign(dvQ(key), { last: dvTrades[0].px, lastBuy: dvTrades[0].buy });
            dvDirty.tape = dvDirty.book = dvDirty.stats = true;
        } catch (err) { console.warn(err); }
    }
    async function dvLoadOi() {
        const key = dvKey();
        if (dvItem.venue !== 'bn') return;  // Hyperliquid는 가격 스트림에 같이 온다
        try {
            const d = await (await fetch(`${BN_REST}/openInterest?symbol=${dvItem.sym}`)).json(), q = dvQ(key);
            q.oi = d.openInterest * (q.mark || q.px || 0);
            if (key === dvKey()) dvDirty.stats = true;
        } catch (err) { console.warn(err); }
    }

