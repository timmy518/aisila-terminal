    let indGroup = store.get('indGroup', 'main');

    function renderIndicators() {
        const ind = macro.indicators;
        staleSub('ind-sub', '미국 · 최근 발표치 · FRED', ind ? 'indicators' : '');
        if (!ind) { $('indicators').innerHTML = noDataWhy('indicators'); return; }
        const groups = ind.groups || [{ key: 'main', name: '주요', cards: ind.cards }];  // 묶음(주요·고용·물가)
        const group = groups.find((g) => g.key === indGroup) || groups[0];
        chips('ind-tabs', groups.map((g) => [g.key, g.name]), group.key, (v) => { indGroup = v; store.set('indGroup', v); renderIndicators(); });
        $('indicators').innerHTML = group.cards.map((c) => {
            const digits = c.digits ?? (c.unit === 'K' ? 0 : 1), signed = c.signed ?? c.unit === 'K';
            const fmt = (v) => (signed && v > 0 ? '+' : '') + v.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits }) + c.unit;
            const d = new Date(c.date + 'T00:00:00'), freq = c.freq || (c.id.startsWith('A191') ? 'q' : 'm');
            const period = freq === 'q' ? `${d.getFullYear()}년 ${Math.floor(d.getMonth() / 3) + 1}분기` : freq === 'w' ? `${d.getMonth() + 1}/${d.getDate()} 주` : `${d.getFullYear() % 100}년 ${d.getMonth() + 1}월`;
            const arrow = c.value > c.prev ? '▲' : c.value < c.prev ? '▼' : '–';
            return `<div class="ind-card"><div class="nm">${esc(c.name)}</div><div class="val">${fmt(c.value)}<small>${arrow}</small></div><div class="meta">이전 ${fmt(c.prev)} · ${period}</div>${sparkline(c.spark, '')}</div>`;
        }).join('');
    }
