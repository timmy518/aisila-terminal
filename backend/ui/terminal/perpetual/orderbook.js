
    $('dv-list').onclick = (ev) => { const row = ev.target.closest('[data-id]'); if (row) dvSelect(dvById.get(row.dataset.id)); };
    $('dv-tape').onclick = (ev) => { const row = ev.target.closest('[data-k]'); if (row) dvSelect(dvById.get(row.dataset.k)); };
    $('dv-q').addEventListener('input', (ev) => { dvFilter = ev.target.value; dvListAt = 0; dvDirty.list = true; });
    chips('dv-sort', [['vol', '거래대금'], ['up', '상승'], ['down', '하락'], ['name', '이름']], dvSort, (v) => { dvSort = v; store.set('dvSort', v); dvListAt = 0; dvDirty.list = true; });
    chips('dv-venue-pick', [['all', '전체'], ['bn', 'Binance'], ['hl', 'Hyperliquid']], dvVenue, (v) => { dvVenue = v; store.set('dvVenue', v); dvListAt = 0; dvDirty.list = true; });
