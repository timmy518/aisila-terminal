
    // ---------------------------------------------------------------- 매크로 탭의 지역별 화면 (한국·일본·중국·유럽·크립토)
    // 서버(regions.py)가 주는 '칸' 목록을 그대로 그린다: 칸마다 종류(kind)와 자료가 온다. 미국은 위의 기존 화면 그대로다
    const MACRO_REGIONS = [['us', '미국'], ['kr', '한국'], ['jp', '일본'], ['cn', '중국'], ['eu', '유럽'], ['crypto', '크립토']];
    let macroRegion = store.get('macroRegion', 'us');
    if (!MACRO_REGIONS.some(([key]) => key === macroRegion)) macroRegion = 'us';
    const regionData = {};

    function regionPanel(p) {
        const spark = (v) => v && v.length > 1 ? sparkline(v, '') : '<svg></svg>';
        const num = (v, unit) => unit === '%' ? pctCell(v) : v == null ? '<span class="flat">–</span>' : `<span class="${v > 0 ? 'up' : v < 0 ? 'down' : 'flat'}">${(v > 0 ? '+' : '') + v.toLocaleString('en-US', { maximumFractionDigits: 1 })}</span>`;
        let body = '';
        if (p.kind === 'error') body = `<div class="empty">이 칸의 자료를 받지 못했습니다<br><span class="g-note" style="white-space:normal">${esc(p.error || '')}</span></div>`;
        else if (p.kind === 'cards') body = `<div class="ind-grid rg-cards">${p.items.map((c) => `<div class="ind-card" title="${esc(c.tip || '')}"><div class="nm">${esc(c.name)}</div><div class="val">${esc(c.value)}<small>${c.dir > 0 ? '▲' : c.dir < 0 ? '▼' : ''}</small></div><div class="meta">${esc(c.note || '')}</div>${c.spark ? spark(c.spark) : ''}</div>`).join('')}</div>`;
        else if (p.kind === 'rows') body = `<div class="gauge">${p.rows.map((r) => `<div class="rg-row" title="${esc(r.note || '')}"><span class="nm">${esc(r.name)}</span><span class="val">${esc(r.value)}</span><span class="${r.cls || 'flat'}">${esc(r.chg || '')}</span>${spark(r.spark)}</div>`).join('')}</div>`;
        else if (p.kind === 'perf') body = `<div class="gauge"><div class="asset-row g-note"><span></span>${p.cols.map((c) => `<span>${esc(c)}</span>`).join('')}</div>`
            + `${p.rows.map((r) => `<div class="asset-row" title="${esc(r.sym || '')}"><span style="overflow:hidden;text-overflow:ellipsis">${esc(r.name)}</span>${r.vals.map(pctCell).join('')}</div>`).join('')}</div>`;
        else if (p.kind === 'bars') {
            const top = Math.max(1e-9, ...p.rows.map((r) => Math.abs(r.vals[0] || 0))), grid = `grid-template-columns: 96px minmax(0, 1fr) repeat(${p.cols.length}, 56px)`;  // 막대 길이의 기준: 가장 크게 움직인 줄
            const bar = (v) => `<div class="zbar"><i style="${v >= 0 ? 'left:50%' : 'right:50%'};width:${Math.abs(v || 0) / top * 50}%;background:var(${v >= 0 ? '--text-up' : '--text-down'})"></i></div>`;
            body = `<div class="gauge"><div class="rg-bar g-note" style="${grid}"><span></span><span></span>${p.cols.map((c) => `<span>${esc(c)}</span>`).join('')}</div>`
                + `${p.rows.map((r) => `<div class="rg-bar" style="${grid}" title="${esc(r.tip || r.sym || '')}"><span>${esc(r.name)}</span>${bar(r.vals[0])}${r.vals.map((v) => num(v, p.unit)).join('')}</div>`).join('')}</div>`;
        } else if (p.kind === 'curve') {
            const all = p.points.flatMap((x) => [x.now, x.month]), lo = Math.min(...all), span = (Math.max(...all) - lo) || 1;
            const line = (key) => p.points.map((x, i) => `${((i + 0.5) / p.points.length * 100).toFixed(1)},${(37 - (x[key] - lo) / span * 34).toFixed(1)}`).join(' ');
            body = `<div class="gauge"><svg class="plot rg-plot" viewBox="0 0 100 40" preserveAspectRatio="none">`
                + `<polyline fill="none" stroke="#777" stroke-width="1" stroke-dasharray="3 2" vector-effect="non-scaling-stroke" points="${line('month')}"/>`
                + `<polyline fill="none" stroke="var(--text-accent)" stroke-width="1.6" vector-effect="non-scaling-stroke" points="${line('now')}"/></svg>`
                + `<div class="curve-labels">${p.points.map((x) => `<div><b>${x.now.toFixed(2)}</b>${esc(x.name)}</div>`).join('')}</div>`
                + `<div class="g-note"><span style="color:var(--text-accent)">━ 현재</span> · <span>┄ 한 달 전</span> · ${esc(p.asof || '')} 기준</div></div>`;
        } else if (p.kind === 'gauge') body = `<div class="gauge">${p.groups.map((g) => fgGroup(esc(g.name), esc(g.source), g, g.parts || [], esc(g.why || '')) + (g.foot ? `<div class="g-note" style="white-space:normal;margin-top:4px">${esc(g.foot)}</div>` : '')).join('')}</div>`;
        return `<div class="panel" data-id="${esc(p.id)}" style="--w:${p.w || 2}"><div class="panel-title">${esc(p.title)} <span class="sub">${esc(p.sub || '')}</span></div>${body}</div>`;
    }
