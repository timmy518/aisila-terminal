
    // ---------------------------------------------------------------- 시작
    function start(root) {
        root.innerHTML = `<div class="panel"><div class="panel-title">자료 <span class="sub" id="lab-count"></span></div>`
            + `<div class="panel-body" id="lab-items"></div><div class="lab-subhead">＋ 자료 추가 <small>목록에서 고르기 · 찾기 · 코드 · 붙여 넣기</small></div>`
            + `<div id="lab-catbox" style="display:flex;flex-direction:column;flex:1;min-height:0"></div></div>`
            + `<div class="panel"><div class="panel-title">랩 <span class="sub" id="lab-sub"></span></div><div class="lab-bar"><span id="lab-period"></span><span id="lab-logs"></span></div><div id="lab-chart"></div><div id="lab-results"></div></div>`
            + `<div class="panel"><div class="panel-title">도구 <span class="right" id="lab-side"></span></div><div class="lab-side" id="lab-sidebox"></div></div>`;
        chart = new LabChart(el('lab-chart'));
        chart.onHover = onHover;
        chips('lab-period', [['1', '1년'], ['3', '3년'], ['5', '5년'], ['10', '10년'], ['0', '전체']], '0', (v) => setPeriod(Number(v)));
        renderSideTabs();
        const loadCatalog = () => getJSON('/api/mkt/lab/catalog').then((c) => { catalog = c; renderCatalog(); }).catch(() => { msg = '자료 목록을 받지 못했습니다'; renderCatalog(); });
        renderCatalog(); loadCatalog();  // 자료 고르기는 처음부터 열어 둔다 (10-28)
        el('lab-items').addEventListener('click', onItems); el('lab-items').addEventListener('change', onItems);
        el('lab-catbox').addEventListener('click', onCatalogClick); el('lab-catbox').addEventListener('input', onCatalogInput);
        el('lab-catbox').addEventListener('keydown', (ev) => { if (ev.key === 'Enter' && ev.target.id === 'lab-key' && ev.target.value.trim()) { addData(ev.target.value); if (!msg) { ev.target.value = ''; renderItems(); } } });
        el('lab-logs').addEventListener('click', (ev) => { const k = ev.target.dataset.log; if (k) { ws.logs[k] = !ws.logs[k]; refresh(); } });
        el('lab-sidebox').addEventListener('click', (ev) => {
            if (ev.target.dataset.a === 'win-color') { const w = ws.compare.wins[Number(ev.target.dataset.i)]; w.color = COLORS[(COLORS.indexOf(w.color) + 1) % COLORS.length]; return refresh(); }
            if (ev.target.dataset.view) { ws.view.kind = ev.target.dataset.view; renderView(el('lab-sidebox')); if (ws.view.on) refresh(); else save(); return; }
            onSide(ev);
        });
        el('lab-sidebox').addEventListener('input', (ev) => { if (side === 'compare' && ev.target.type === 'range') onCompareInput(ev); });
        el('lab-sidebox').addEventListener('change', (ev) => { if (side === 'compare' && ev.target.type !== 'range') onCompareInput(ev); else if (side === 'view') onViewInput(ev); });
        let stored = null; try { stored = JSON.parse(localStorage.getItem('labWs') || 'null'); } catch (e) { /* 깨진 저장분은 버린다 */ }
        openWorkspace(stored && Array.isArray(stored.items) ? stored : blank());
    }
