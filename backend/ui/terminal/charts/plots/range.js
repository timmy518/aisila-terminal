    function plotRanges(o, n, seen) {
        const span = (axis, from, to) => {
            let lo = Infinity, hi = -Infinity;
            o.series.forEach((s) => { if ((s.axis || 'l') === axis) for (let i = from; i <= to; i++) { const v = s.ys[i]; if (v != null && isFinite(v)) { if (v < lo) lo = v; if (v > hi) hi = v; } } });
            if (lo === Infinity) return from > 0 || to < n - 1 ? span(axis, 0, n - 1) : null;  // 보이는 구간에 값이 없으면 전체 기준
            if (o.zero && axis === 'l') { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
            if (hi === lo) { hi += Math.abs(hi) * 0.01 || 1; lo -= Math.abs(lo) * 0.01 || 1; }
            const pad = (hi - lo) * 0.06;
            return [o.zero && axis === 'l' && lo === 0 ? 0 : lo - pad, o.zero && axis === 'l' && hi === 0 ? 0 : hi + pad];
        };
        return { l: span('l', seen[0], seen[1]), r: span('r', seen[0], seen[1]) };
    }
