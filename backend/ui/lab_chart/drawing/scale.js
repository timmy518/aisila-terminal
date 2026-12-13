    function labPaneScale(chart, pane, axes, r) {
        const ranges = {}, ys = {};
        axes.forEach((a) => { ranges[a] = chart.yRange(pane, a); });
        const yOf = (a) => { const q = ranges[a]; if (!q) return () => NaN; return q.log ? (v) => (v > 0 ? r.y + r.h - (Math.log10(v) - Math.log10(q.lo)) / (Math.log10(q.hi) - Math.log10(q.lo)) * r.h : NaN) : (v) => r.y + r.h - (v - q.lo) / (q.hi - q.lo) * r.h; };
        axes.forEach((a) => { ys[a] = yOf(a); });
        pane._ranges = ranges; pane._ys = ys;
        return {ranges, ys};
    }
