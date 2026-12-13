    function renderAssets() {
        const rows = macro.assets;
        $('assets').innerHTML = !rows ? noData : rows.map((a) => `<div class="asset-row" title="${esc(a.sym)}"><span>${esc(a.name)}</span>${pctCell(a.d1)}${pctCell(a.w1)}${pctCell(a.m1)}${pctCell(a.ytd)}</div>`).join('');
    }

    function renderSectorTable() {
        const rows = macro.sectors;
        if (!rows || !rows.length) { $('sector-table').innerHTML = noData; return; }
        const top = Math.max(1, ...rows.map((s) => Math.abs(s.d1 || 0)));  // 막대 길이의 기준: 가장 크게 움직인 섹터
        const bar = (v) => `<div class="zbar"><i style="${v >= 0 ? 'left:50%' : 'right:50%'};width:${Math.abs(v || 0) / top * 50}%;background:var(${v >= 0 ? '--text-up' : '--text-down'})"></i></div>`;
        $('sector-table').innerHTML = rows.slice().sort((a, b) => (b.d1 || 0) - (a.d1 || 0)).map((s) => `<div class="sec-row" title="${esc(s.sym)}"><span>${esc(s.name)}</span>${bar(s.d1)}${pctCell(s.d1)}${pctCell(s.d5)}${pctCell(s.d20)}</div>`).join('');
    }

    function renderVol() {
        const rows = macro.vol;
        if (!rows || !rows.length) { $('vol').innerHTML = noData; return; }
        const by = Object.fromEntries(rows.map((v) => [v.sym, v])), near = by['^VIX'], far = by['^VIX3M'];
        const ratio = near && far ? near.value / far.value : null;
        $('vol-sub').textContent = ratio == null ? '' : `VIX÷3개월 ${ratio.toFixed(2)} · 1 넘으면 단기 불안`;  // 좁으면 뒤쪽이 잘리므로 숫자를 앞에
        $('vol-sub').title = 'VIX를 3개월 VIX로 나눈 값. 1을 넘으면 석 달 뒤보다 당장의 불안이 더 큰 상태입니다.';
        // 변동성은 오르는 쪽이 불안이라 등락에 초록·빨강을 쓰지 않는다
        $('vol').innerHTML = rows.map((v) => `<div class="vol-row" title="${esc(v.note)}"><span>${esc(v.name)}</span><span style="color:var(--text-bright)">${v.value.toFixed(2)}</span><span class="flat">${v.chg > 0 ? '▲' : v.chg < 0 ? '▼' : ''}${Math.abs(v.chg).toFixed(2)}</span>${sparkline(v.spark, '')}</div>`).join('');
    }
