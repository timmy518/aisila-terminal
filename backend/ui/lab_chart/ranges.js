    P.layout = function () {
        const h = this.el.clientHeight, panes = this.spec.panes, total = panes.reduce((t, p) => t + (p.weight || 1), 0) || 1, usable = h - PAD.top - PAD.bottom - PAD.gap * Math.max(0, panes.length - 1);
        let y = PAD.top;
        return panes.map((p) => { const ph = Math.max(20, usable * (p.weight || 1) / total), r = { y, h: ph }; y += ph + PAD.gap; return r; });
    };
    // 한 칸의 한 축에 대해, 보이는 구간의 값 범위를 구한다
    P.yRange = function (pane, axis) {
        let lo = Infinity, hi = -Infinity; const log = pane.log && (axis in pane.log ? pane.log[axis] : pane.log[sideOf(axis)]), [v0, v1] = this.view;
        pane.series.forEach((s) => {
            if (axisOf(s) !== axis) return;
            const a = lowerBound(s._pos, v0), b = lowerBound(s._pos, v1 + 1e-9);
            for (let k = Math.max(0, a - 1); k < Math.min(s._pos.length, b + 1); k++) {
                if (s._pos[k] < v0 - 1e-9 || s._pos[k] > v1 + 1e-9) continue;
                const i = s._idx[k], top = s.type === 'candle' && s.h ? s.h[i] : s.y[i], bottom = s.type === 'candle' && s.l ? s.l[i] : s.y[i];
                if (log && !(bottom > 0)) continue;
                if (top > hi) hi = top; if (bottom < lo) lo = bottom;
            }
            if (s.type === 'bar' && !log) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
        });
        if (lo === Infinity) return null;
        if (log) { const a = Math.log10(lo), b = Math.log10(hi), pad = (b - a) * 0.06 || 0.05; return { lo: Math.pow(10, a - pad), hi: Math.pow(10, b + pad), log: true }; }
        const pad = (hi - lo) * 0.07 || Math.abs(hi) * 0.02 || 1;
        return { lo: lo === 0 ? 0 : lo - pad, hi: hi === 0 ? 0 : hi + pad, log: false };
    };

