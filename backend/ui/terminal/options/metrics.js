    const optMid = (r) => !r ? 0 : r[1] > 0 && r[2] > 0 ? (r[1] + r[2]) / 2 : r[3] || r[2] || r[1] || 0;
    const optSum = (rows, f) => rows.reduce((t, r) => t + f(r), 0);
    function optTotals(exps) {
        const t = { cVol: 0, pVol: 0, cOi: 0, pOi: 0, cPrem: 0, pPrem: 0 };
        exps.forEach((e) => {
            e.calls.forEach((r) => { t.cVol += r[4]; t.cOi += r[5]; t.cPrem += r[4] * optMid(r) * 100; });
            e.puts.forEach((r) => { t.pVol += r[4]; t.pOi += r[5]; t.pPrem += r[4] * optMid(r) * 100; });
        });
        return t;
    }
    // 맥스 페인: 만기 가격이 그 행사가일 때 옵션 매수자들이 받는 돈의 합이 가장 작은 곳
    function optMaxPain(e) {
        let best = null, bestPay = Infinity;
        const pay = e.strikes.map((s) => {
            const c = optSum(e.calls, (r) => r[5] * Math.max(0, s - r[0])) * 100, p = optSum(e.puts, (r) => r[5] * Math.max(0, r[0] - s)) * 100;
            if (c + p < bestPay) { bestPay = c + p; best = s; }
            return [c, p];
        });
        return { strike: best, pay };
    }
    function optAtm(e, spot) {
        const both = e.strikes.filter((s) => e.call.has(s) && e.put.has(s));
        if (!both.length) return null;
        const k = both.reduce((a, b) => Math.abs(b - spot) < Math.abs(a - spot) ? b : a), c = e.call.get(k), p = e.put.get(k);
        const ivs = [c[6], p[6]].filter((v) => v > 0), iv = ivs.length ? ivs.reduce((a, b) => a + b, 0) / ivs.length : 0;
        const straddle = optMid(c) + optMid(p);
        // 기대 변동폭: 등가격 콜+풋 가격(시장이 값을 매긴 폭). 호가가 없으면 IV로 계산
        const move = straddle > 0 ? straddle : spot * iv * Math.sqrt(e.dte / 365);
        if (!(move > 0)) return null;  // 호가도 IV 도 없으면(OCC 미결제약정만일 때) 폭을 셀 수 없다 — ±$0.00 대신 '–' (12-08)
        return { strike: k, iv, move, pct: move / spot * 100 };
    }
