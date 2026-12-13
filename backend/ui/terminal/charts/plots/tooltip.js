    function showPlotHint(el, ev) {
        const p = el._plot, g = el._geo, tip = $('map-tip');
        if (!p || !g) return;
        const i = Math.max(0, Math.min(g.n - 1, Math.floor((ev.clientX - el.getBoundingClientRect().left + el.scrollLeft - g.padL) / g.step)));
        const fmt = (s) => ((s.axis === 'r' ? p.y2Fmt : p.yFmt) || ((v) => v.toLocaleString('en-US', { maximumFractionDigits: 2 })));
        tip.innerHTML = `<b style="color:var(--text-accent)">${esc((p.tipX || p.xFmt || String)(p.xs[i]))}</b>` + p.series.filter((s) => s.name && s.ys[i] != null && isFinite(s.ys[i]))
            .map((s) => `<br><span style="color:${typeof s.color === 'function' ? s.color(s.ys[i]) : s.color}">■</span> ${esc(s.name)} ${fmt(s)(s.ys[i])}`).join('');
        placeTip(tip, ev);
    }
