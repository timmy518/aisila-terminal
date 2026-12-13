    function cmpWindow(src, win) {  // 한 구간의 점들: x(기준일부터 지난 기간 + 이동), y(값 방식에 따라 바꾼 것)
        const c = ws.compare, a = F.toDay(win.anchor), x = [], y = [], days = [];
        let base = NaN; for (let i = 0; i < src.t.length && periods(a, src.t[i], c.unit) <= 0; i++) if (isFinite(src.v[i])) base = src.v[i];  // 기준일(이 든 달·주)의 값, 없으면 그 직전 값
        src.t.forEach((d, i) => { const e = periods(a, d, c.unit); if (e < -c.before || e > c.after || !isFinite(src.v[i])) return;
            const v = c.mode === 'raw' ? src.v[i] : c.mode === 'diff' ? src.v[i] - base : c.mode === 'pct' ? (src.v[i] / base - 1) * 100 : src.v[i] / base * 100;
            if (isFinite(v)) { x.push(e + (Number(win.shift) || 0)); days.push(d); y.push(v); } });
        return { x, y, days, anchor: a };
    }
    function interp(w, at) { const n = w.x.length; if (!n || at < w.x[0] - 1e-9 || at > w.x[n - 1] + 1e-9) return NaN; let k = 0; while (k < n - 2 && w.x[k + 1] < at) k++; if (n === 1) return w.y[0]; const span = w.x[k + 1] - w.x[k]; return span ? w.y[k] + (w.y[k + 1] - w.y[k]) * (at - w.x[k]) / span : w.y[k]; }
    function cmpPair(base, other) {  // 기준 구간의 점 위치에서 두 곡선을 짝짓는다
        const x = [], a = [], b = [];
        base.x.forEach((at, i) => { const v = interp(other, at); if (isFinite(v) && isFinite(base.y[i])) { x.push(at); a.push(base.y[i]); b.push(v); } });
        const d = (arr) => arr.slice(1).map((v, i) => v - arr[i]);
        return { n: x.length, level: safe(() => F.stats.pearson(a, b)), change: x.length > 2 ? safe(() => F.stats.pearson(d(a), d(b))) : NaN, slopeA: x.length > 1 ? safe(() => F.stats.slopeOf(a, x)) : NaN, slopeB: x.length > 1 ? safe(() => F.stats.slopeOf(b, x)) : NaN };
    }
    function compareBest() {  // 기준 구간(첫 구간)과 수준 상관이 가장 높아지는 이동 폭을 찾는다. 겹치는 부분이 기준 구간의 2/3보다 적어지는 이동은 보지 않는다 (조금만 겹칠수록 상관은 우연히 높아진다)
        const c = ws.compare, src = cmpSource();
        if (!src || c.wins.length < 2) return;
        const step = c.unit === 'M' ? 0.5 : 1, reach = c.before + c.after, base = cmpWindow(src, { ...c.wins[0] }), need = Math.max(4, Math.ceil(base.x.length * 2 / 3)), s0 = Number(c.wins[0].shift) || 0;
        c.wins.slice(1).forEach((win) => { let best = null; for (let s = -reach; s <= reach + 1e-9; s += step) { const p = cmpPair(base, cmpWindow(src, { ...win, shift: s0 + s })); if (p.n >= need && isFinite(p.level) && (!best || p.level > best.r + 1e-12)) best = { s, r: p.level }; } if (best) win.shift = s0 + best.s; });
    }
