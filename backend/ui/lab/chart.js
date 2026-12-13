    function drawn(it) {  // 차트에 넘길 한 줄
        const s = valueOf(it), base = { name: `${it.var} ${it.name}`, color: it.color, type: it.type, axis: it.axis };
        if (it.type !== 'candle') return { ...base, x: s.t, y: s.v };
        const k = candlesOf(s, it.candle);
        return { ...base, name: base.name + (coarser(s, it.candle) ? ` (${CANDLES.find((c) => c[0] === it.candle)[1]})` : ''), x: k.t, y: k.v, o: k.o, h: k.h, l: k.l };
    }
    function redraw() {
        if (ws.view && ws.view.on) { cmp = viewBuild(); if (cmp.spec) { chart.set(cmp.spec, false); return; } }
        else if (ws.compare.on) { cmp = compareBuild(); chart.set(cmp.spec, false); return; }
        else cmp = null;
        const used = panesInUse();
        chart.set({ xMode: 'date', panes: used.map((n, i) => ({ weight: i === 0 && used.length > 1 ? 2 : 1, log: Object.fromEntries(axesIn(n).map((a) => [a, !!ws.logs[n + a]])),
            series: ws.items.filter((it) => it.show && it.pane === n && F.isSeries(valueOf(it))).map(drawn) })) }, true);
    }
    function setPeriod(years) {
        if (!chart.xs.length) return;
        if (!years) return chart.fit();
        const end = chart.xs[chart.xs.length - 1];
        chart.setRange(end - Math.round(years * 365.25), end);
    }
    function onHover(info, ev) {
        const tip = el('map-tip');
        if (!info || !info.rows.length) { tip.hidden = true; return; }
        tip.innerHTML = `<b style="color:var(--text-accent)">${esc(info.label)}</b>` + info.rows.map((r) => `<br><span style="color:${r.color}">■</span> ${esc(r.name)} ${esc(r.text)}`).join('');
        placeTip(tip, ev);
    }
