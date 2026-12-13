    function connectStocks(symbols) {
        if (symbols.length) streamBase = symbols;
        if (!YAHOO_DIRECT) { yRelay = true; if (!stockWs) stockWs = { readyState: 3, send() {}, close() {} }; return; }  // 직접 연결을 열지 않는다 — 처음부터 NAS가 대신 받은 값 (아래 YAHOO_DIRECT)
        const ws = stockWs = new WebSocket('wss://streamer.finance.yahoo.com/?version=2');
        const mark = $('mk-live');
        const all = [...new Set([...streamBase, ...Object.keys(TAPE_STOCKS), ...tickSubs.keys()])];  // 주요 시장 목록 + 체결 테이프 종목 + 실시간 차트가 보는 종목
        let opened = false;
        ws.onopen = () => { opened = true; yFails = 0; yRelay = false; stockOpenAt = Date.now(); mark.textContent = '● 실시간'; mark.className = 'sub live'; ws.send(JSON.stringify({ subscribe: all })); };  // 직접 되면 대신 받기를 끈다
        ws.onmessage = (ev) => {
            try {
                const msg = JSON.parse(ev.data);
                const tick = msg.type === 'pricing' ? decodeTick(msg.message) : {};
                if (tick.sym && tick.price > 0) yahooTick(tick);
            } catch (err) { console.warn(err); }
        };
        ws.onerror = () => ws.close();
        ws.onclose = () => {  // 스트림이 끊겨도 10초 갱신은 계속 돈다
            stockOpenAt = 0;
            if (!opened && ++yFails >= 2) yRelay = true;  // 열리기도 전에 두 번 실패 → 이 브라우저는 Yahoo 스트림에 못 붙는다 → NAS가 대신 받는다
            if (!yRelay) { mark.textContent = '10초 갱신'; mark.className = 'sub'; }
            setTimeout(() => connectStocks(streamBase), yRelay ? 300000 : 5000);  // 대신 받는 동안에는 직접 연결을 5분마다만 다시 해 본다
        };
    }
    function yahooTick(tick) {  // Yahoo 틱 하나 (직접 받은 것이든 NAS가 대신 받은 것이든)
        const ok = fresher(tick.sym, tick.time, 'y');  // 다른 출처에서 이미 더 새로운 값을 받았으면 가격으로는 쓰지 않는다
        const subs = tickSubs.get(tick.sym);
        if (subs) { tick.stale = !ok; tick.src = 'y'; subs.forEach((fn) => { try { fn(tick); } catch (err) { console.warn(err); } }); }
        if (!ok) return;
        onTick(tick.sym, tick.price);
        if (TAPE_STOCKS[tick.sym]) { tapeSrcAt.y = Date.now(); tapeTick(tick.sym, tick.price); }
    }
