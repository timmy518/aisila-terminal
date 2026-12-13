    function watchCrypto(live, iv, pair, venue, onBar, onDeal, say, stops, isClosed) {
        let attempt = 0, active = null, retry = null, ping = null;
        // 재접속이 반복돼도 차트의 정리 목록에는 하나의 함수만 등록한다.
        stops.push(() => {
            clearTimeout(retry);
            clearInterval(ping);
            const ws = active;
            active = null;
            if (ws) {
                ws.onclose = ws.onopen = ws.onerror = ws.onmessage = null;
                ws.close();
            }
        });
        const open = () => {
            if (isClosed()) return;
            const ws = new WebSocket(live.kind === 'hl' ? HL_WS : live.kind === 'bnf' ? `${BN_WS}/market/stream?streams=${pair}@kline_${iv}/${pair}@aggTrade`
                : `${['wss://stream.binance.com:9443', 'wss://data-stream.binance.vision'][attempt++ % 2]}/stream?streams=${pair}@kline_${iv}/${pair}@aggTrade`);
            active = ws;
            ws.onopen = () => {
                if (active !== ws || isClosed()) return;
                say(`● ${venue} 건별 실시간`, true);
                if (live.kind !== 'hl') return;
                [{ type: 'candle', coin: live.sym, interval: iv }, { type: 'trades', coin: live.sym }].forEach((subscription) => ws.send(JSON.stringify({ method: 'subscribe', subscription })));
                ping = setInterval(() => { if (ws.readyState === 1) ws.send('{"method":"ping"}'); }, 45000);  // 조용하면 1분 뒤 끊기므로
            };
            ws.onmessage = ev => {
                if (active === ws && !isClosed()) readCryptoEvent(live, iv, ev, onBar, onDeal);
            };
            ws.onclose = () => {
                if (active !== ws) return;
                active = null;
                clearInterval(ping);
                if (!isClosed()) {
                    say('다시 붙는 중', false);
                    retry = setTimeout(open, 3000);
                }
            };
            ws.onerror = () => ws.close();
        };
        open();
    }
