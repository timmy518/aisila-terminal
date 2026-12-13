
    function toggleMap(open) {
        $('map-overlay').hidden = !open;
        $('map-tip').hidden = true;
        if (open) renderMap($('map-big'), true);
    }

    function showMapTip(ev) {
        const tile = ev.target.closest('.mt'), tip = $('map-tip');
        const kr = !!tile && mapMkt !== 'us' && !!tile.closest('#pmap');  // 지도 페이지에서 한국을 고른 때 (10-28)
        const r = tile && (kr ? krBySym : mapBySym).get(tile.dataset.sym);
        if (!r) { tip.hidden = true; return; }
        const part = (label, pct) => `${label} <span class="${pct > 0 ? 'up' : pct < 0 ? 'down' : 'flat'}">${signed(pct)}%</span>`;
        if (kr) {
            const won = (v) => (v >= 1e12 ? (v / 1e12).toFixed(1) + '조' : Math.round(v / 1e8).toLocaleString('ko-KR') + '억');
            tip.innerHTML = `<b style="color:var(--text-accent)">${esc(r.name)}</b> <span class="dim">${esc(r.sym)}</span><br><span class="dim">${esc(r.sector)} · ${esc(r.ind)} · 비중 ${r.w.toFixed(2)}% · 시총 ${won(r.cap)}원</span><br>`
                + `${Math.round(r.price).toLocaleString('ko-KR')}원 · ${part('1D', r.d1)} · ${part('5D', r.d5)} · ${part('20D', r.d20)}`
                + ((r.cands || []).some((c) => c[1] !== r.ind) ? `<br><span class="dim">다른 업종: ${r.cands.filter((c) => c[1] !== r.ind).slice(0, 3).map((c) => esc(c[1])).join(' · ')}</span>` : '');
            placeTip(tip, ev);
            return;
        }
        tip.innerHTML = `<b style="color:var(--text-accent)">${esc(r.sym)}</b> ${esc(stockName(r))}<br><span class="dim">${esc(r.sector)} · ${esc(r.ind)} · 비중 ${r.w.toFixed(2)}%</span><br>`
            + `$${r.price.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}${r.ext ? ' <span class="dim">(시간외 · 1D는 정규장 종가 대비)</span>' : ''} · ${part('1D', r.d1)} · ${part('5D', r.d5)} · ${part('20D', r.d20)}`;
        placeTip(tip, ev);
    }
