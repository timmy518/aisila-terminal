    bindSearch('op-q', 'op-suggest', (sym) => opLoad(sym));
    chips('op-range', [['10', '±10%'], ['20', '±20%'], ['40', '±40%'], ['all', '전체']], opWide, (v) => { opWide = v; store.set('opWide', v); if (opData) opRender(); });
    $('op-range').title = '그림과 체인에 보여줄 행사가 범위 (현재가 기준)';
    $('op-head').onclick = (ev) => { if (ev.target.closest('[data-opkeys]')) toggleSettings(true, 'optkeys'); };  // '열쇠 넣기' → 설정 창 옵션 자료 칸
    $('op-tabs').onclick = (ev) => { const btn = ev.target.closest('[data-v]'); if (btn) { opView = btn.dataset.v; store.set('opView', opView); opRender(); } };
    $('op-exp').onchange = (ev) => { opExp = Number(ev.target.value); if (opView === 'sim') simApply(sim.tpl); opRender(); };
