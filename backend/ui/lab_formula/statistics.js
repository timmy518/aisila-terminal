
    // ---------------------------------------------------------------- 통계 계산 (배열에 대해)
    const sum = (a) => a.reduce((t, v) => t + v, 0);
    const mean = (a) => a.length ? sum(a) / a.length : NaN;
    const variance = (a, pop) => { const n = a.length; if (n < (pop ? 1 : 2)) return NaN; const m = mean(a); return a.reduce((t, v) => t + (v - m) * (v - m), 0) / (pop ? n : n - 1); };
    const sd = (a, pop) => Math.sqrt(variance(a, pop));
    const sorted = (a) => a.slice().sort((x, y) => x - y);
    function quantile(a, q) { if (!a.length) return NaN; const s = sorted(a), p = (s.length - 1) * q, lo = Math.floor(p), hi = Math.ceil(p); return s[lo] + (s[hi] - s[lo]) * (p - lo); }
    function covar(x, y) { const n = x.length; if (n < 2) return NaN; const mx = mean(x), my = mean(y); let t = 0; for (let i = 0; i < n; i++) t += (x[i] - mx) * (y[i] - my); return t / (n - 1); }
    function pearson(x, y, w) {
        const n = x.length; if (n < 2) return NaN;
        const ws = w || x.map(() => 1), sw = sum(ws); let mx = 0, my = 0;
        for (let i = 0; i < n; i++) { mx += ws[i] * x[i]; my += ws[i] * y[i]; }
        mx /= sw; my /= sw;
        let sxy = 0, sxx = 0, syy = 0;
        for (let i = 0; i < n; i++) { const dx = x[i] - mx, dy = y[i] - my; sxy += ws[i] * dx * dy; sxx += ws[i] * dx * dx; syy += ws[i] * dy * dy; }
        return sxx > 0 && syy > 0 ? sxy / Math.sqrt(sxx * syy) : NaN;
    }
