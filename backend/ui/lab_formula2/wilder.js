
    // ---------------------------------------------------------------- 기술지표 (가격 자료. 고가·저가·거래량이 있으면 그것을 쓰고, 없으면 종가로 대신한다)
    const C9 = '기술지표';
    const H = (s) => s.h || s.v, L = (s) => s.l || s.v;
    const wilder = (s, n) => { const k = 1 / n; let e = NaN; return map(s, (v) => (e = ok(e) ? v * k + e * (1 - k) : v)); };
    def('rsi', 'RSI', C9, '상대강도지수 (Wilder, 0~100). 70 위면 과열, 30 아래면 침체', ['s:가격', 'n:창=14'], 'series', (s, n) => { const d = shiftCalc(s, 1, (a, b) => a - b), up = map(d, (v) => Math.max(v, 0)), dn = map(d, (v) => Math.max(-v, 0)), au = wilder(up, n), ad = wilder(dn, n); return mk(s.t, au.v.map((u, i) => (ok(u) && ok(ad.v[i]) ? (ad.v[i] === 0 ? 100 : 100 - 100 / (1 + u / ad.v[i])) : NaN)), s); });
