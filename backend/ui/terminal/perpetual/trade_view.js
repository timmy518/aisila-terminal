    function dvRenderTape() {
        const all = dvTapeMode === 'all', rows = all ? dvAll : dvTrades;
        $('dv-tape-head').innerHTML = all ? '<span>시각</span><span class="nm">상품</span><span>가격</span><span>금액</span>' : '<span>시각</span><span>가격</span><span>수량</span><span>금액</span>';
        $('dv-tape-sub').textContent = all ? '비트코인 · 이더리움의 5만 달러 이상 체결 · 누르면 그 상품으로' : '초록 = 매수 체결 · 빨강 = 매도 체결';
        $('dv-tape').innerHTML = rows.map((r) => {
            const t = new Date(r.time), px = `<span class="${r.buy ? 'up' : 'down'}">${dvPx(r.px, Math.max(dvDpOf(r.key), dvDp([r.px])))}</span>`, item = dvById.get(r.key);
            return `<div class="dv-tape-row${r.usd >= 100000 ? ' big' : ''}"${all ? ` data-k="${esc(r.key)}"` : ''}><span class="t">${hhmm(t)}:${pad(t.getSeconds())}</span>`
                + (all ? `<span class="nm">${esc(item.name || dvTicker(item))}</span>${px}` : `${px}<span>${dvSz(r.sz)}</span>`) + `<span>${dvUsd(r.usd)}</span></div>`;
        }).join('') || '<div class="empty">체결을 기다리는 중...</div>';
    }
