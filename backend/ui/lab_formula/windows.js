
    // ---------------------------------------------------------------- 자료에 대한 계산 틀
    const map = (s, f) => mk(s.t, s.v.map((v, i) => (ok(v) ? f(v, i) : NaN)), s);
    function shiftCalc(s, n, f) { n = Math.round(n); return mk(s.t, s.v.map((v, i) => (i - n >= 0 && i - n < s.v.length && ok(v) && ok(s.v[i - n]) ? f(v, s.v[i - n]) : NaN)), s); }
    // 이동 계산: 최근 n개 값(빈값 없이 n개가 찼을 때만)으로 f를 계산
    function roll(s, n, f) {
        n = Math.max(1, Math.round(n));
        const out = new Array(s.v.length).fill(NaN);
        for (let i = n - 1; i < s.v.length; i++) { const w = s.v.slice(i - n + 1, i + 1); if (w.every(ok)) out[i] = f(w, i); }
        return mk(s.t, out, s);
    }
    function roll2(a, b, n, f) {
        n = Math.max(2, Math.round(n));
        const bv = alignTo(a, b), out = new Array(a.v.length).fill(NaN);
        for (let i = n - 1; i < a.v.length; i++) { const x = a.v.slice(i - n + 1, i + 1), y = bv.slice(i - n + 1, i + 1); if (x.every(ok) && y.every(ok)) out[i] = f(x, y); }
        return mk(a.t, out, a);
    }
    const slopeOf = (y, x, w) => { const r = ols(y, [x || y.map((_, i) => i)], w); return r.beta[1]; };
    function agoChange(s, days) {  // 약 days일 전 값 대비 변화율(%)
        return mk(s.t, s.v.map((v, i) => { const j = indexAt(s, s.t[i] - days); return ok(v) && j >= 0 && ok(s.v[j]) && s.t[i] - s.t[j] <= days * 1.2 + 10 && s.v[j] !== 0 ? (v / s.v[j] - 1) * 100 : NaN; }), s);
    }
