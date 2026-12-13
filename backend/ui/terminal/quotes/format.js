
    // ---------------------------------------------------------------- 시세: 티커 띠, 주요 시장

    let marketTf = store.get('marketTf', '5m');
    const rowData = new Map();      // 종목 -> 화면에 그려진 시세
    const marketNodes = new Map();  // 종목 -> 주요 시장 목록의 행
    const tickerNodes = new Map();  // 종목 -> 티커 띠의 칸 (두 벌)
    const live = new Map();         // 종목 -> { price, at } 스트림으로 받은 최신가
    const liveDirty = new Set();

    function fmtPrice(r) {
        if (r.kind === 'yield') return r.price.toFixed(3) + '%';
        const dp = r.kind === 'fx4' ? 4 : r.price >= 100000 ? 0 : r.price >= 1000 ? 1 : 2;
        return r.price.toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp });
    }

    function fmtChange(r) {
        if (!r.prev) return { cls: 'flat', text: '–' };
        const diff = r.price - r.prev;
        const cls = diff > 0 ? 'up' : diff < 0 ? 'down' : 'flat';
        const size = r.kind === 'yield' ? Math.abs(diff * 100).toFixed(1) + 'bp' : Math.abs(diff / r.prev * 100).toFixed(2) + '%';
        return { cls, text: (diff > 0 ? '▲' : diff < 0 ? '▼' : '') + size };
    }

