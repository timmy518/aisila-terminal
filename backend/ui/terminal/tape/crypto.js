
    function renderTape() {
        if (!tapeDirty) return;
        tapeDirty = false;
        const box = $('tape');
        const kind = tapeKind();
        if (kind === 'stock' || kind === 'kr') {  // 차례로 도는 테이프(미국·국내): 크립토 테이프와 같이 새 줄이 맨 위에 붙는다
            box.innerHTML = (kind === 'kr' ? tapeKrRows : stockRows).map((r) => {
                const pct = r.pct === null ? '' : Math.abs(r.pct) < 0.005 ? '—' : (r.pct > 0 ? '▲' : '▼') + Math.abs(r.pct).toFixed(2) + '%';
                return `<div class="tape-row" title="${r.tip}"><span class="t">${r.time}</span><span class="nm">${esc(r.name)}</span><span class="px${r.move > 0 ? ' up' : r.move < 0 ? ' down' : ''}">${r.price}</span><span class="df ${r.pct > 0.005 ? 'up' : r.pct < -0.005 ? 'down' : 'flat'}">${pct}</span></div>`;
            }).join('') || '<div class="empty">시세를 기다리는 중...</div>';
            return;
        }
        box.innerHTML = tapeRows.map((r) => {
            const cls = r.diff > 0 ? 'up' : r.diff < 0 ? 'down' : 'flat';
            const diff = r.diff === null ? '' : r.diff === 0 ? '–' : (r.diff > 0 ? '▲' : '▼') + Math.abs(r.diff).toFixed(r.dp);
            return `<div class="tape-row"><span class="t">${r.time}</span><span class="nm">${esc(r.name)}</span><span class="px">${r.price}</span><span class="df ${cls}">${diff}</span></div>`;
        }).join('');
    }
