    function dvRenderList() {
        const q = dvFilter.trim().toLowerCase(), pct = (x) => x.prev ? (x.px - x.prev) / x.prev * 100 : 0;
        // 주요 상품(비트코인·이더리움)은 맨 위에 두고, 나머지는 그 아래에 고른 순서(거래대금·상승·하락·이름)로 둔다
        const main = [], rest = [];
        dvById.forEach((item) => {
            const x = dvQuote[item.id];
            if (x && x.px && (dvVenue === 'all' || item.venue === dvVenue) && (!q || item.sym.toLowerCase().includes(q) || item.name.toLowerCase().includes(q))) (item.main ? main : rest).push([item, x]);
        });
        rest.sort(dvSort === 'vol' ? (a, b) => (b[1].vol || 0) - (a[1].vol || 0) : dvSort === 'up' ? (a, b) => pct(b[1]) - pct(a[1]) : dvSort === 'down' ? (a, b) => pct(a[1]) - pct(b[1]) : (a, b) => a[0].sym.localeCompare(b[0].sym));
        const total = main.length + rest.length, rows = main.concat(rest.slice(0, 200));
        $('dv-count').textContent = total ? `${total.toLocaleString('en-US')}개` : '';
        $('dv-list').innerHTML = rows.map(([item, x]) => {
            const p = x.prev ? pct(x) : null;
            return `<div class="dv-list-row${item === dvItem ? ' sel' : ''}${main.length && rest.length && item === rest[0][0] ? ' first' : ''}" data-id="${esc(item.id)}"><span class="nm">${item.main ? esc(item.name) + ' ' : ''}<small>${esc(dvTicker(item))} · ${item.venue === 'bn' ? 'BN' : 'HL'}${!item.main && item.name ? ' · ' + esc(item.name) : ''}</small></span>`
                + `<span class="px">${dvPx(x.px, x.dp)}</span><span class="${tone(p)}">${p == null ? '–' : signed(p) + '%'}</span><span class="flat">${x.vol ? dvUsd(x.vol) : '–'}</span></div>`;
        }).join('') + (total > rows.length ? `<div class="dv-note">${total.toLocaleString('en-US')}개 중 ${rows.length}개 표시 · 검색으로 좁혀 보세요</div>` : '')
            || `<div class="empty">${dvById.size > PERP_MAIN.length ? '해당하는 상품이 없습니다' : '연결 중...'}</div>`;
    }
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
