    function watchCrypto(live, iv, pair, venue, onBar, onDeal, say, stops, isClosed) {
        let attempt = 0;
        const open = () => {
            if (isClosed()) return;
            const ws = new WebSocket(live.kind === 'hl' ? HL_WS : live.kind === 'bnf' ? `${BN_WS}/market/stream?streams=${pair}@kline_${iv}/${pair}@aggTrade`
                : `${['wss://stream.binance.com:9443', 'wss://data-stream.binance.vision'][attempt++ % 2]}/stream?streams=${pair}@kline_${iv}/${pair}@aggTrade`);
            let ping = null;
            ws.onopen = () => {
                say(`● ${venue} 건별 실시간`, true);
                if (live.kind !== 'hl') return;
                [{ type: 'candle', coin: live.sym, interval: iv }, { type: 'trades', coin: live.sym }].forEach((subscription) => ws.send(JSON.stringify({ method: 'subscribe', subscription })));
                ping = setInterval(() => { if (ws.readyState === 1) ws.send('{"method":"ping"}'); }, 45000);  // 조용하면 1분 뒤 끊기므로
            };
            ws.onmessage = ev => readCryptoEvent(live, iv, ev, onBar, onDeal);
            ws.onclose = () => { clearInterval(ping); if (!isClosed()) { say('다시 붙는 중', false); setTimeout(open, 3000); } };
            ws.onerror = () => ws.close();
            stops.push(() => { ws.onclose = null; clearInterval(ping); ws.close(); });
        };
        open();
    }
