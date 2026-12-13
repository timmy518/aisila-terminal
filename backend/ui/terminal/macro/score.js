
    function renderHistory() {
        const rows = macro.history || [];
        $('history-sub').textContent = rows.length ? `NAS에 기록 · ${rows.length}거래일 (${rows[0].date}부터)` : '';
        if (rows.length < 2) {
            $('history').innerHTML = `<div class="empty">${rows.length ? '기록이 하루치입니다. 거래일이 쌓이면 선으로 이어집니다.' : '아직 기록이 없습니다'}</div>`;
            return;
        }
        const line = (key) => rows.map((r, i) => `${(i / (rows.length - 1) * 100).toFixed(1)},${(62 - (r[key] - 1) / 4 * 60).toFixed(1)}`).join(' ');
        const last = rows[rows.length - 1];
        $('history').innerHTML = `<svg viewBox="0 0 100 64" preserveAspectRatio="none"><line x1="0" x2="100" y1="32" y2="32" stroke="#333" stroke-dasharray="2 2" vector-effect="non-scaling-stroke"/>`
            + `<polyline fill="none" stroke="var(--text-blue)" stroke-width="1.2" vector-effect="non-scaling-stroke" points="${line('d20')}"/>`
            + `<polyline fill="none" stroke="var(--text-accent)" stroke-width="1.4" vector-effect="non-scaling-stroke" points="${line('d1')}"/></svg>`
            + `<div class="legend"><span style="color:var(--text-accent)">━ 1일 기준 ${last.d1.toFixed(2)}</span><span style="color:var(--text-blue)">━ 20일 기준 ${last.d20.toFixed(2)}</span><span>점선 = 3점(중립)</span></div>`;
    }

