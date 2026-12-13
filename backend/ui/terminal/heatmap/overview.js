    function renderHeat() {
        const box = $('heat'), W = box.clientWidth, H = box.clientHeight;
        box.classList.toggle('zoomable', mapRows.length > 0);
        $('heat-sub').textContent = mapRows.length ? 'S&P 500 섹터별 · 눌러서 종목 지도' : '미국 섹터 ETF';
        if (onPage('map') && mapMkt !== 'us') renderPmap();  // 지도 페이지에서 한국을 고른 때 (10-28)
        if (mapRows.length) {
            if (onPage('market')) renderSectorHeat(box);
            if (onPage('map') && mapMkt === 'us') renderMap($('pmap'), true);
            if (!$('map-overlay').hidden) renderMap($('map-big'), true);
            return;
        }
        if (!W || !H || !sectors.length) return;
        const cap = { d1: 2, d5: 4, d20: 8 }[sectorTf];  // 이 등락률(%)에서 색이 가장 진해진다
        box.innerHTML = squarify(sectors.map((s) => ({ ...s, v: s.weight })), 0, 0, W, H).map((r) => {
            const pct = r[sectorTf];
            const alpha = pct == null ? 0 : 0.15 + 0.75 * Math.min(1, Math.abs(pct) / cap);
            const bg = pct == null ? '#222' : pct >= 0 ? `rgba(22,160,80,${alpha})` : `rgba(215,45,45,${alpha})`;
            const small = r.w < r.name.length * 12 + 10 || r.h < 36;  // 이름이 안 들어가는 칸은 티커와 숫자만 작게
            const text = pct == null ? '–' : (pct > 0 ? '+' : '') + pct.toFixed(2);
            return `<div class="tile${small ? ' small' : ''}" style="left:${r.x}px;top:${r.y}px;width:${r.w}px;height:${r.h}px;background:${bg}" title="${esc(r.name)} (${esc(r.sym)}) ${text}%"><span class="nm">${esc(small ? r.sym : r.name)}</span><span class="pc">${text}${small ? '' : '%'}</span></div>`;
        }).join('');
    }
