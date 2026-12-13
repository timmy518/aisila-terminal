
    // 감마 노출(GEX): 주가가 1% 움직일 때 딜러가 헤지로 사고팔아야 하는 금액. 딜러가 콜은 사 있고 풋은 팔아 있다고 가정하는 통상의 추정
    // 콜 월·풋 월 = 콜(풋)의 감마×미결제가 가장 큰 행사가. 감마 플립 = 주가가 얼마일 때 전체 감마의 부호가 바뀌는지
    const FLIP_DAYS = 10;  // 플립은 곧 만기가 오는 옵션으로 계산한다. 먼 만기까지 넣으면 감마가 넓게 퍼져 현재가에서 멀리 벗어난 값이 나온다
    function optGex(exps, spot) {
        const by = new Map(), calls = new Map(), puts = new Map();
        let net = 0;
        exps.forEach((e) => {
            const add = (r, sign, side) => {
                const g = r[8] * r[5] * 100 * spot * spot * 0.01;
                if (!g) return;
                by.set(r[0], (by.get(r[0]) || 0) + sign * g); side.set(r[0], (side.get(r[0]) || 0) + g); net += sign * g;
            };
            e.calls.forEach((r) => add(r, 1, calls)); e.puts.forEach((r) => add(r, -1, puts));
        });
        const strikes = [...by.keys()].sort((a, b) => a - b), peak = (side) => { let best = null, top = 0; side.forEach((g, k) => { if (g > top) { top = g; best = k; } }); return best; };
        const near = exps.length > 1 && exps.some((e) => e.dte > 0 && e.dte <= FLIP_DAYS) ? exps.filter((e) => e.dte <= FLIP_DAYS) : exps, legs = [];
        near.forEach((e) => { const T = e.dte / 365; if (T > 0) { e.calls.forEach((r) => { if (r[5] && r[6] > 0) legs.push([1, r[0], T, r[6], r[5]]); }); e.puts.forEach((r) => { if (r[5] && r[6] > 0) legs.push([-1, r[0], T, r[6], r[5]]); }); } });
        let flip = null, prev = null;
        for (let k = -60; k <= 60 && legs.length; k++) {  // 주가를 ±15% 범위로 옮겨 가며 전체 감마를 다시 계산한다
            const S = spot * (1 + k * 0.0025);
            let total = 0;
            for (const [sign, K, T, iv, oi] of legs) total += sign * bsGamma(S, K, T, iv) * oi;
            if (prev && (prev[1] < 0) !== (total < 0)) {
                const cross = prev[0] + (S - prev[0]) * (0 - prev[1]) / (total - prev[1]);
                if (flip == null || Math.abs(cross - spot) < Math.abs(flip - spot)) flip = cross;
            }
            prev = [S, total];
        }
        return { by, strikes, net, callWall: peak(calls), putWall: peak(puts), flip };
    }
