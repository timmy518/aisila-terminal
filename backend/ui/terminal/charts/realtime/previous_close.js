    function previousLiveClose(bars, intraday, gmt) {
        if (!intraday || !bars.length) return null;
        const day = (bar) => Math.floor((bar.raw + gmt) / 86400);
        const today = day(bars[bars.length - 1]);
        for (let i = bars.length - 2; i >= 0; i--) {
            if (day(bars[i]) < today) return bars[i].close;
        }
        return null;
    }
