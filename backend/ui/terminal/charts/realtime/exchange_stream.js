    async function openExchangeChart(feed, tf, series, say, stops, isClosed) {
        const {setAll, exchange} = series;
        const iv = TF_BINANCE[tf], pair = feed.sym.toLowerCase(), venue = feed.kind === 'hl' ? 'Hyperliquid' : feed.kind === 'bnf' ? '바이낸스 선물' : '바이낸스';
        const rows = await cryptoHistory(feed, iv, tf);
        if (isClosed()) return;
        if (!rows || !rows.length) throw new Error(`${venue} 404`);
        setAll(rows);
        const {onBar, onDeal} = exchange();
        watchCrypto(feed, iv, pair, venue, onBar, onDeal, say, stops, isClosed);
    }
