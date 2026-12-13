
    function renderRecession() {
        const rows = macro.recession;
        if (!rows) { $('recession').innerHTML = noDataWhy('recession'); return; }
        const count = (state) => rows.filter((r) => r.state === state).length;
        const fmt = (r) => r.id === 'IC4WSA' ? `${Math.round(r.value / 1000)}천 건 <span class="g-note">${esc(r.extra)}</span>` : `${r.value.toFixed(r.id === 'GDPNOW' ? 1 : 2)}${esc(r.unit)}`;
        staleSub('rec-sub', `경고 ${count('alert')} · 주의 ${count('warn')} · 정상 ${count('ok')} (경험칙 기준)`, 'recession');
        $('recession').innerHTML = rows.map((r) => `<div class="rec-row" title="${esc(r.note)} · ${esc(r.date)} 기준"><i class="dot ${r.state}"></i><span class="nm">${esc(r.name)}</span><span class="val">${fmt(r)}</span>${sparkline(r.spark, '')}</div>`).join('');
    }
