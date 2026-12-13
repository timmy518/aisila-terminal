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

    function renderLiquidity() {
        const q = macro.liquidity;
        if (!q) { $('liquidity').innerHTML = noDataWhy('liquidity'); return; }
        const usd = (v) => Math.abs(v) >= 0.1 ? `${v.toFixed(2)}조` : `${Math.round(v * 10000).toLocaleString('en-US')}억`;  // 단위: 조 달러
        const delta = (v) => `<span class="${v > 0 ? 'up' : v < 0 ? 'down' : 'flat'}">${v > 0 ? '+' : v < 0 ? '−' : ''}${usd(Math.abs(v))}</span>`;
        staleSub('liq-sub', `${monthDay(q.asof)} 기준 · 달러`, 'liquidity');
        $('liquidity').innerHTML = `<div><span class="g-big" style="color:var(--text-bright)">${q.net.toFixed(2)}조</span> <span class="g-note">순유동성</span></div>`
            + `<div class="g-note" style="color:var(--text-main)">4주 ${delta(q.chg4)} · 13주 ${delta(q.chg13)}</div>${sparkline(q.spark, q.chg13 >= 0 ? 'up' : 'down')}`
            + q.parts.map((p) => `<div class="g-row"><span>${esc(p.name)}</span><span>${usd(p.value)}</span><span>${delta(p.chg13)}</span></div>`).join('')
            + `<div class="g-note" title="순유동성 = 연준 총자산 − 재무부 일반계정 − 역레포. 늘면 시중에 돈이 풀리는 방향입니다.">= 총자산 − 재무부 계정 − 역레포 · 오른쪽은 13주 변화</div>`;
    }

    function renderRecession() {
        const rows = macro.recession;
        if (!rows) { $('recession').innerHTML = noDataWhy('recession'); return; }
        const count = (state) => rows.filter((r) => r.state === state).length;
        const fmt = (r) => r.id === 'IC4WSA' ? `${Math.round(r.value / 1000)}천 건 <span class="g-note">${esc(r.extra)}</span>` : `${r.value.toFixed(r.id === 'GDPNOW' ? 1 : 2)}${esc(r.unit)}`;
        staleSub('rec-sub', `경고 ${count('alert')} · 주의 ${count('warn')} · 정상 ${count('ok')} (경험칙 기준)`, 'recession');
        $('recession').innerHTML = rows.map((r) => `<div class="rec-row" title="${esc(r.note)} · ${esc(r.date)} 기준"><i class="dot ${r.state}"></i><span class="nm">${esc(r.name)}</span><span class="val">${fmt(r)}</span>${sparkline(r.spark, '')}</div>`).join('');
    }
