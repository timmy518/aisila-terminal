    function dvRenderStats() {
        const key = dvKey(), q = dvQuote[key] || {}, dp = dvDpOf(key);
        const px = q.last || q.px, pct = q.px && q.prev ? (q.px - q.prev) / q.prev * 100 : null;
        const basis = q.mark && q.index ? (q.mark - q.index) / q.index * 1e4 : null;
        const left = q.nextFunding ? Math.max(0, q.nextFunding - Date.now()) : null;
        const funding = q.funding == null ? '–' : `${(q.funding * 100).toFixed(4)}%` + (dvItem.venue === 'hl' ? ' /시간' : left == null ? '' : ` · ${Math.floor(left / 3600000)}:${pad(Math.floor(left / 60000) % 60)} 뒤`);
        const cell = (label, value, cls) => `<div><small>${label}</small><b class="${cls || ''}">${value}</b></div>`;
        $('dv-name').textContent = dvItem.name || dvTicker(dvItem);
        $('dv-venue').textContent = `${DV_VENUE[dvItem.venue]} 무기한 · ${dvItem.sym}`;
        $('dv-stats').innerHTML = cell('현재가', px ? dvPx(px, dp) : '–') + cell('24시간', pct == null ? '–' : signed(pct) + '%', pct > 0 ? 'up' : pct < 0 ? 'down' : '')
            + cell('기초자산 가격', q.index ? dvPx(q.index, dp) : '–') + cell('괴리', basis == null ? '–' : `${basis > 0 ? '+' : ''}${basis.toFixed(1)}bp`)
            + cell('펀딩', funding) + cell('미결제약정', q.oi ? dvUsd(q.oi) : '–') + cell('24시간 대금', q.vol ? dvUsd(q.vol) : '–');
        $('dv-foot').textContent = DV_NOTE;
    }
