    function paintLivePrice(head, bars, prevClose) {
        const last = bars[bars.length - 1]; if (!last) return;
        const base = prevClose || (bars.length > 1 ? bars[bars.length - 2].close : last.open), pct = base ? (last.close / base - 1) * 100 : 0, dp = last.close >= 1 ? 2 : 5;
        head.querySelector('.rt-px').textContent = last.close.toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp });
        const chg = head.querySelector('.rt-chg'); chg.textContent = `${pct >= 0 ? '+' : ''}${pct.toFixed(2)}%`; chg.className = 'rt-chg ' + (pct > 0 ? 'up' : pct < 0 ? 'down' : 'flat');
    }
