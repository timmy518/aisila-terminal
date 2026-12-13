    function liveSeries(chart, head, tf) {
        const intraday = tf !== 'D' && tf !== 'W';
        let bars = [], prevClose = null, gmt = 0;  // bars: { raw(초), open, high, low, close, vol }
        const paintHead = () => paintLivePrice(head, bars, prevClose);
        const shape = (x) => ({ timestamp: x.raw * 1000, open: x.open, high: x.high, low: x.low, close: x.close, volume: x.vol });
        const paintLast = () => { chart.updateData(shape(bars[bars.length - 1])); paintHead(); };
        const setAll = (rows, offset = 0) => {
            gmt = offset;
            bars = rows.map(([t, o, h, l, c, v]) => ({ raw: t, open: o, high: h, low: l, close: c, vol: v }));
            if (bars.length) chart.setPriceVolumePrecision(bars[bars.length - 1].close >= 1 ? 2 : 5, 0);
            chart.applyNewData(bars.map(shape));
            prevClose = previousLiveClose(bars, intraday, gmt);
            paintHead();
        };
        const onPrice = (price, ms, added) => {
            const change = mergeLiveTick(bars, tf, gmt, price, ms, added);
            if (!change) return;
            if (change.rollover) prevClose = change.close;
            paintLast();
        };
        function addVolume(added) {
            const last = bars[bars.length - 1];
            if (added && last) {
                last.vol += added;
                paintLast();
            }
        }
        function reconcile(rows) {
            updateRecentBars(bars, rows, bar => chart.updateData(shape(bar)));
            paintHead();
        }
        return {setAll, onPrice, addVolume, reconcile, exchange: () => cryptoBarHandlers(bars, paintLast)};
    }
