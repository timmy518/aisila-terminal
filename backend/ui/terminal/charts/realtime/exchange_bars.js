    // 봉 흐름은 거래량과 새 봉을 맞추고, 체결 흐름은 체결이 날 때마다 마지막 봉의 값을 고친다
    function cryptoBarHandlers(bars, paintLast) {
        const onBar = (raw, open, high, low, close, vol) => {
            const last = bars[bars.length - 1];
            const bar = {raw, open, high, low, close, vol};
            if (last && raw === last.raw) bars[bars.length - 1] = bar;
            else if (!last || raw > last.raw) bars.push(bar);
            else return;
            paintLast();
        };
        const onDeal = (price) => {
            const last = bars[bars.length - 1];
            if (!last || !(price > 0)) return;
            last.high = Math.max(last.high, price);
            last.low = Math.min(last.low, price);
            last.close = price;
            paintLast();
        };
        return {onBar, onDeal};
    }
