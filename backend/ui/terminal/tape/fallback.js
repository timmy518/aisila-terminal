
    // 서버의 일괄 조회(구글, 안 되면 Yahoo)를 읽는다. 등락률의 기준은 늘 받아 두고, 가격은 아직 값이 없는 종목에만 쓴다. force면(실시간 출처가 다 끊겼을 때) 가격도 전부 이것으로 고친다
    function readTape(force) {
        getJSON('/api/mkt/tape').then((data) => {
            const regular = marketStatus()[0] === '정규장';
            data.rows.forEach((r) => {
                if (!TAPE_STOCKS[r.sym]) return;
                const base = regular ? r.prev : r.price, price = !regular && r.ext ? r.ext : r.price;  // 장외 시간의 등락률은 마지막 정규장 종가 대비
                if (base) tapePrev[r.sym] = base;
                if (!price || !(force || lastStock[r.sym] === undefined)) return;
                const rounded = Math.round(price * 10000) / 10000;
                if (force && lastStock[r.sym] !== rounded) tickT[r.sym] = Date.now();
                lastStock[r.sym] = rounded;
            });
            if (force) tapeSource = data.source || '';
        }).catch((err) => { if (force) tapeSource = ''; console.warn(err); });
    }

    // Yahoo 스트림이나 서버가 모은 값이 들어오는 동안은 그것만 쓴다. 스트림이 10초 넘게 끊겨 있거나, 붙어 있는데도 1분 넘게 아무 값도 안 오면 서버의 일괄 조회를 5초마다 읽는다
    function checkTapeFallback() {
        if (document.hidden || !onPage('market') || tapeKind() !== 'stock') return;
        if (Date.now() - tapeSeedAt > 300000) { tapeSeedAt = Date.now(); readTape(false); }
        if (marketStatus()[0] === '휴장') return;
        if (Date.now() - tradeLiveAt < 30000) { tapeSource = 'stream'; return; }  // 서버가 모은 값(구글·Finnhub)이 들어오고 있다
        const open = (stockWs && stockWs.readyState === 1 && stockOpenAt) || (yRelay && Date.now() - yRelayAt < 10000);  // NAS 대신 받기가 돌고 있어도 열려 있는 것으로
        if (open && (Date.now() - stockTickAt < 60000 || Date.now() - stockOpenAt < 20000)) { tapeSource = 'stream'; return; }
        if (!open && !tapeSource && Date.now() - bootAt < 10000) return;  // 막 열었을 때는 스트림이 붙기를 잠깐 기다린다
        if (Date.now() - tapeFallbackAt < 5000) return;
        tapeFallbackAt = Date.now();
        readTape(true);
    }
