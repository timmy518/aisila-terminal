    // 틱 하나를 마지막 봉에 넣는다. 봉의 시간이 넘어갔으면 새 봉을 연다 (일봉은 거래소 날짜가 바뀌었을 때, 주봉은 마지막 봉만 고친다)
    function mergeLiveTick(bars, tf, gmt, price, ms, added) {
        const intraday = tf !== 'D' && tf !== 'W';
        const last = bars[bars.length - 1];
        if (!last || !(price > 0)) return;
        const t = Math.floor(ms / 1000);
        if (t < last.raw) return;
        const start = intraday ? t - t % TF_SEC[tf] : last.raw;
        const day = (sec) => Math.floor((sec + gmt) / 86400);
        const fresh = intraday ? start > last.raw : tf === 'D' && day(t) > day(last.raw);
        const rollover = fresh && intraday && day(start) > day(last.raw);
        if (fresh) {
            bars.push({raw: intraday ? start : t, open: price, high: price, low: price,
                close: price, vol: added || 0});
        } else {
            last.high = Math.max(last.high, price);
            last.low = Math.min(last.low, price);
            last.close = price;
            last.vol += added || 0;
        }
        return {rollover, close: last.close};
    }
