
    // 어느 출처에서든 새 값이 오면 그 종목의 마지막 가격만 고쳐 둔다. 테이프에는 rotateTape가 차례가 온 종목을 그때의 값으로 띄운다
    function tapeTick(sym, price) { lastStock[sym] = Math.round(price * 10000) / 10000; stockTickAt = Date.now(); }

    // 미국주식 테이프. 체결을 하나하나 찍지 않고, 종목을 묶음 순서대로 돌아가며 한 줄씩 띄운다: 그 순간의 마지막 가격(실시간)과 전일 종가 대비 등락률.
    // 시각은 줄을 띄운 때이고, 그 가격이 생긴 때(출처가 준 마지막 체결 시각)는 줄에 마우스를 올리면 나온다. 가격 색은 그 종목을 지난번에 띄웠을 때보다 올랐는지 내렸는지
    function rotateTape() {
        const kind = tapeKind();
        if (document.hidden || !onPage('market') || (kind !== 'stock' && kind !== 'kr')) return;
        const kr = kind === 'kr', order = kr ? TAPE_ORDER_KR : TAPE_ORDER, rows = kr ? tapeKrRows : stockRows;  // 국내 테이프(10-28)도 같은 방식 — 이름만, 가격은 원
        for (let tries = 0; tries < order.length; tries++) {
            const sym = order[(kr ? tapeKrAt++ : tapeAt++) % order.length], price = lastStock[sym];
            if (price === undefined) continue;  // 아직 값을 못 받은 종목은 건너뛴다
            const prev = tapePrev[sym], shown = tapeShown[sym], now = new Date(), at = tickT[sym] ? new Date(tickT[sym]) : null;
            rows.unshift({ time: `${hhmm(now)}:${pad(now.getSeconds())}`, tip: at ? `마지막 체결 ${hhmm(at)}:${pad(at.getSeconds())}` : '', name: kr ? TAPE_STOCKS_KR[sym] : `${TAPE_STOCKS[sym]} (${sym})`,
                price: kr ? price.toLocaleString('ko-KR', { maximumFractionDigits: 0 }) : price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
                pct: prev ? (price / prev - 1) * 100 : null, move: shown === undefined || shown === price ? 0 : price > shown ? 1 : -1 });
            tapeShown[sym] = price;
            rows.length = Math.min(rows.length, 60);
            tapeDirty = true;
            return;
        }
    }
