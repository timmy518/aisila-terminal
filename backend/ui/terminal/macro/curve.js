    function renderCurve() {
        const c = macro.curve;
        if (!c) { $('curve').innerHTML = noDataWhy('curve'); return; }
        const all = c.points.flatMap((p) => [p.now, p.month]), lo = Math.min(...all), span = (Math.max(...all) - lo) || 1;
        const line = (key) => c.points.map((p, i) => `${((i + 0.5) / c.points.length * 100).toFixed(1)},${(37 - (p[key] - lo) / span * 34).toFixed(1)}`).join(' ');
        const gap = (v) => `<span class="${v < 0 ? 'down' : 'up'}">${signed(v)}%p</span>`;
        const trend = c.spread2y.spark;
        staleSub('curve-sub', `미 국채 · ${monthDay(c.asof)} 기준`, 'curve');
        $('curve').innerHTML = `<svg class="plot" viewBox="0 0 100 40" preserveAspectRatio="none">`
            + `<polyline fill="none" stroke="#777" stroke-width="1" stroke-dasharray="3 2" vector-effect="non-scaling-stroke" points="${line('month')}"/>`
            + `<polyline fill="none" stroke="var(--text-accent)" stroke-width="1.6" vector-effect="non-scaling-stroke" points="${line('now')}"/></svg>`
            + `<div class="curve-labels">${c.points.map((p) => `<div><b>${p.now.toFixed(2)}</b>${esc(p.name)}</div>`).join('')}</div>`
            + `<div class="g-note"><span style="color:var(--text-accent)">━ 현재</span> · <span>┄ 한 달 전</span></div>`
            + `<div class="g-row" style="grid-template-columns:minmax(0,1fr) 70px"><span>장단기 금리차 10년−2년 ${gap(c.spread2y.value)} · 10년−3개월 ${gap(c.spread3m.value)}</span>${sparkline(trend, trend[trend.length - 1] >= trend[0] ? 'up' : 'down')}</div>`;
    }
