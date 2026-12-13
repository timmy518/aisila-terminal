    function dvSetBook(bids, asks) {
        dvBook = { bids: bids.map(([p, s]) => [+p, +s]), asks: asks.map(([p, s]) => [+p, +s]), dp: dvDp(bids.concat(asks).map((l) => l[0])), at: Date.now() };
        dvDirty.book = true;
    }

    // buy: 사는 쪽이 호가를 치고 들어온 체결
    function dvTrade(key, time, px, sz, buy) {
        const row = { key, time, px, sz, buy, usd: px * sz }, item = dvById.get(key);
        if (key === dvKey()) {
            dvTrades.unshift(row);
            if (dvTrades.length > 1 && dvTrades[1].time > time) dvTrades.sort((a, b) => b.time - a.time);  // 지난 체결 묶음이 늦게 와도 시간순을 지킨다
            dvTrades.length = Math.min(dvTrades.length, 80);
            Object.assign(dvQ(key), { last: dvTrades[0].px, lastBuy: dvTrades[0].buy });
            dvDirty.tape = dvDirty.book = dvDirty.stats = true;
        }
        // '주요' 테이프: 지난 체결 묶음은 빼고, 크립토는 너무 잦아서 5만 달러 이상만
        if (dvTapeMode === 'all' && item && item.main && time > Date.now() - 60000 && (!item.crypto || row.usd >= 50000)) {
            dvAll.unshift(row);
            dvAll.length = Math.min(dvAll.length, 80);
            dvDirty.tape = true;
        }
    }
