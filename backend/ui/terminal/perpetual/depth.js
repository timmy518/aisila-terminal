    function dvRenderBook() {
        const box = $('dv-book'), live = dvBook && Date.now() - dvBook.at < 5000, sub = $('dv-book-sub');
        sub.textContent = live ? '● 실시간' : '연결 중';
        sub.className = 'sub ' + (live ? 'live' : 'dead');
        if (!dvBook || !dvBook.bids.length || !dvBook.asks.length) { box.innerHTML = '<div class="empty">호가를 기다리는 중...</div>'; return; }
        const room = box.clientHeight - 62, levels = Math.max(5, Math.min(20, Math.floor(room / 34))), dp = dvBook.dp;
        box.style.setProperty('--lv', Math.max(15, Math.min(22, Math.floor(room / 2 / levels) - 2)) + 'px');  // 칸이 크면 줄을 키워 빈 자리를 줄인다
        const side = (rows) => { let sum = 0; return rows.slice(0, levels).map(([p, s]) => [p, s, sum += p * s]); };
        const bids = side(dvBook.bids), asks = side(dvBook.asks);
        const bidSum = bids[bids.length - 1][2], askSum = asks[asks.length - 1][2], top = Math.max(bidSum, askSum) || 1;
        const row = (cls, [p, s, sum]) => `<div class="dv-lv ${cls}"><i style="width:${(sum / top * 100).toFixed(1)}%"></i><span>${dvPx(p, dp)}</span><span>${dvSz(s)}</span><span>${dvUsd(sum)}</span></div>`;
        const q = dvQuote[dvKey()] || {}, gap = asks[0][0] - bids[0][0], mid = (asks[0][0] + bids[0][0]) / 2, share = bidSum / (bidSum + askSum) * 100;
        box.innerHTML = `<div class="dv-side asks">${asks.slice().reverse().map((r) => row('ask', r)).join('')}</div>`
            + `<div class="dv-mid"><b class="${q.last ? (q.lastBuy ? 'up' : 'down') : ''}">${dvPx(q.last || mid, dp)}</b><span>${q.last ? '마지막 체결' : '중간값'} · 호가 차이 ${dvPx(gap, dp)} (${(gap / mid * 1e4).toFixed(1)}bp)</span></div>`
            + `<div class="dv-side">${bids.map((r) => row('bid', r)).join('')}</div>`
            + `<div class="dv-imb"><i style="width:${share.toFixed(1)}%"></i></div><div class="dv-note">매수 잔량 ${share.toFixed(0)}% · 매도 잔량 ${(100 - share).toFixed(0)}% (위아래 ${levels}단, 금액 기준)</div>`;
    }
