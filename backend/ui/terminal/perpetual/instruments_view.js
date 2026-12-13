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
