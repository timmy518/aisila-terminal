
    // 바이낸스 종목 -> [테이프 표시 이름, 주요 시장 목록의 종목(없으면 null)]
    const COINS = {
        BTCUSDT: ['BTC 비트코인', 'BTC-USD'], ETHUSDT: ['ETH 이더리움', 'ETH-USD'], SOLUSDT: ['SOL 솔라나', 'SOL-USD'], XRPUSDT: ['XRP 리플', 'XRP-USD'],
        BNBUSDT: ['BNB 비앤비', 'BNB-USD'], DOGEUSDT: ['DOGE 도지코인', null], ADAUSDT: ['ADA 에이다', null]
    };
    const WS_HOSTS = ['wss://stream.binance.com:9443', 'wss://data-stream.binance.vision'];
    const lastPrice = {};
    let wsAttempt = 0, tapeRows = [], tapeDirty = false;

    function connectTape() {
        const streams = Object.keys(COINS).map((s) => s.toLowerCase() + '@aggTrade').join('/');  // 체결이 날 때마다 온다
        const ws = new WebSocket(`${WS_HOSTS[wsAttempt % WS_HOSTS.length]}/stream?streams=${streams}`);
        ws.onopen = () => { cryptoLive = true; };
        ws.onmessage = (ev) => {
            const d = JSON.parse(ev.data).data;
            const coin = d && COINS[d.s];
            if (!coin) return;
            const price = parseFloat(d.p), prev = lastPrice[d.s];
            if (price === prev) return;  // 같은 가격의 연속 체결은 한 줄로 본다
            lastPrice[d.s] = price;
            if (coin[1]) onTick(coin[1], price);
            const dp = price >= 100 ? 2 : price >= 1 ? 3 : 5;
            const t = new Date(d.T);
            tapeRows.unshift({ time: `${hhmm(t)}:${pad(t.getSeconds())}`, name: coin[0], price: price.toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp }), diff: prev === undefined ? null : price - prev, dp });
            tapeRows.length = Math.min(tapeRows.length, 60);
            tapeDirty = true;
        };
        ws.onerror = () => ws.close();
        ws.onclose = () => {
            cryptoLive = false;
            wsAttempt++;
            setTimeout(connectTape, 3000);
        };
    }
