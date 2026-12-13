    function updateRecentBars(bars, rows, paint) {
        rows.slice(-5).forEach(([raw, open, high, low, close, vol]) => {
            const last = bars[bars.length - 1];
            if (!last || raw < last.raw) return;
            const bar = {raw, open, high, low, close, vol};
            if (raw === last.raw) bars[bars.length - 1] = bar;
            else bars.push(bar);
            paint(bar);
        });
    }
