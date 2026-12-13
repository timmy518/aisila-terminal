
    // 미 국채 경매: 서버의 지역 자료 'us'(regions.py)에서 받는다. 위는 다가오는 경매, 아래는 최근 결과
    function renderAuctions(data) {
        const p = data && data.panels && data.panels.find((x) => x.id === 'auctions');
        if (!p || p.kind !== 'rows') { $('auctions').innerHTML = noData; return; }
        $('auc-sub').textContent = p.sub || '';
        $('auctions').innerHTML = p.rows.map((r) => `<div class="rg-row" title="${esc(r.note || '')}"><span class="nm">${esc(r.name)}</span><span class="val">${esc(r.value)}</span><span class="${r.cls || 'flat'}">${esc(r.chg || '')}</span><svg></svg></div>`).join('') || '<div class="empty">경매 자료가 없습니다</div>';
    }
    async function loadMacro() {
        getJSON('/api/mkt/region/us').then(renderAuctions).catch(() => { $('auctions').innerHTML = '<div class="empty">경매 자료는 서버를 다시 켠 뒤에 나옵니다</div>'; });
        try { macro = await getJSON('/api/mkt/macro'); }
        catch (err) { if (!macro) $('score').innerHTML = '<div class="empty">매크로 데이터를 불러오지 못했습니다</div>'; throw err; }
        asOf('history-sub', macro.ts);
        renderScore(); renderHistory(); renderIndicators(); renderFomc(); renderCurve(); renderLiquidity(); renderRecession(); renderFearGreed();
        renderAssets(); renderSectorTable(); renderVol();
    }
