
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

    function renderTape() {
        if (!tapeDirty) return;
        tapeDirty = false;
        const box = $('tape');
        const kind = tapeKind();
        if (kind === 'stock' || kind === 'kr') {  // 차례로 도는 테이프(미국·국내): 크립토 테이프와 같이 새 줄이 맨 위에 붙는다
            box.innerHTML = (kind === 'kr' ? tapeKrRows : stockRows).map((r) => {
                const pct = r.pct === null ? '' : Math.abs(r.pct) < 0.005 ? '—' : (r.pct > 0 ? '▲' : '▼') + Math.abs(r.pct).toFixed(2) + '%';
                return `<div class="tape-row" title="${r.tip}"><span class="t">${r.time}</span><span class="nm">${esc(r.name)}</span><span class="px${r.move > 0 ? ' up' : r.move < 0 ? ' down' : ''}">${r.price}</span><span class="df ${r.pct > 0.005 ? 'up' : r.pct < -0.005 ? 'down' : 'flat'}">${pct}</span></div>`;
            }).join('') || '<div class="empty">시세를 기다리는 중...</div>';
            return;
        }
        box.innerHTML = tapeRows.map((r) => {
            const cls = r.diff > 0 ? 'up' : r.diff < 0 ? 'down' : 'flat';
            const diff = r.diff === null ? '' : r.diff === 0 ? '–' : (r.diff > 0 ? '▲' : '▼') + Math.abs(r.diff).toFixed(r.dp);
            return `<div class="tape-row"><span class="t">${r.time}</span><span class="nm">${esc(r.name)}</span><span class="px">${r.price}</span><span class="df ${cls}">${diff}</span></div>`;
        }).join('');
    }
