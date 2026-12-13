    function resample(s, to, how) {
        const keyOf = { W: (d) => Math.floor((d + 3) / 7), M: (d) => { const x = new Date(d * 86400000); return x.getUTCFullYear() * 12 + x.getUTCMonth(); }, Q: (d) => { const x = new Date(d * 86400000); return x.getUTCFullYear() * 4 + Math.floor(x.getUTCMonth() / 3); }, A: (d) => new Date(d * 86400000).getUTCFullYear() }[to];
        if (!keyOf) throw new Error("주기는 'W'(주), 'M'(월), 'Q'(분기), 'A'(연) 중 하나입니다");
        const pick = { last: (a) => a[a.length - 1], first: (a) => a[0], mean, sum, max: (a) => Math.max(...a), min: (a) => Math.min(...a) }[how || 'last'];
        if (!pick) throw new Error("모으는 방법은 'last', 'first', 'mean', 'sum', 'max', 'min' 중 하나입니다");
        const t = [], v = []; let bucket = [], key = null, lastDay = 0;
        const flush = () => { if (bucket.length) { t.push(lastDay); v.push(pick(bucket)); } bucket = []; };
        s.t.forEach((d, i) => { if (!ok(s.v[i])) return; const k = keyOf(d); if (k !== key) { flush(); key = k; } bucket.push(s.v[i]); lastDay = d; });
        flush();
        return { t, v, freq: to };
    }
    function ccfRows(a, b, maxlag) {  // 시차 k: a(t)와 b(t-k)의 상관. k>0이면 b가 앞선다
        const bv = alignTo(a, b), rows = [];
        for (let k = -maxlag; k <= maxlag; k++) { const x = [], y = []; for (let i = 0; i < a.v.length; i++) { const j = i - k; if (j >= 0 && j < bv.length && ok(a.v[i]) && ok(bv[j])) { x.push(a.v[i]); y.push(bv[j]); } } rows.push([k, pearson(x, y), x.length]); }
        return rows;
    }
    function dtw(x, y) { const n = x.length, m = y.length; let prev = new Array(m + 1).fill(Infinity); prev[0] = 0; for (let i = 1; i <= n; i++) { const cur = new Array(m + 1).fill(Infinity); for (let j = 1; j <= m; j++) cur[j] = Math.abs(x[i - 1] - y[j - 1]) + Math.min(prev[j], cur[j - 1], prev[j - 1]); prev = cur; } return prev[m]; }
    const zs = (a) => { const m = mean(a), s = sd(a); return a.map((v) => (v - m) / s); };
