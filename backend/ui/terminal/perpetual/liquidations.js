
    // ---- 청산: 바이낸스 무기한 선물 전 종목의 강제 청산 체결 (공개 스트림 !forceOrder, 열쇠 없음). S=SELL이면 롱이 청산된 것(강제 매도), BUY면 숏. Hyperliquid는 공개 청산 스트림이 없다
    let dvLiq = [], dvLiqMode = store.get('dvLiqMode', 'all'), dvLiqAt = 0;
    function dvOpenLiq() {
        dvOpen('bnLiq', `${BN_WS}/market/stream?streams=!forceOrder@arr`, (m) => {
            const o = m.data && m.data.o; if (!o) return;
            const px = +o.ap || +o.p, usd = px * +o.q;
            dvLiq.unshift({ sym: o.s, long: o.S === 'SELL', px, q: +o.q, usd, time: o.T || Date.now() });
            dvLiq.length = Math.min(dvLiq.length, 400);
            dvDirty.liq = true;
        });
    }
    function dvRenderLiq() {
        const now = Date.now(), mine = dvItem.venue === 'bn' ? dvItem.sym : '';
        const rows = dvLiq.filter((r) => dvLiqMode === 'all' || r.sym === mine);
        const win = rows.filter((r) => r.time > now - 300000), sum = (f) => win.filter(f).reduce((t, r) => t + r.usd, 0), L = sum((r) => r.long), S = sum((r) => !r.long);
        const live = dvSockets.bnLiq && dvSockets.bnLiq.readyState === 1;
        $('dv-liq-sub').textContent = `${live ? '● ' : ''}${dvLiqMode === 'all' ? 'Binance 전 종목' : mine ? `Binance ${dvTicker(dvItem)}` : 'Hyperliquid는 청산 스트림이 없습니다'} · 5분 롱 ${dvUsd(L)} · 숏 ${dvUsd(S)}`;
        $('dv-liq').innerHTML = rows.slice(0, 100).map((r) => {
            const t = new Date(r.time), item = dvById.get('bn:' + r.sym);
            return `<div class="dv-liq-row${r.usd >= 100000 ? ' big' : ''}" data-k="bn:${esc(r.sym)}" title="수량 ${dvSz(r.q)} · 눌러서 그 상품으로"><span class="t">${hhmm(t)}:${pad(t.getSeconds())}</span><span class="nm">${esc(item && item.name ? item.name : r.sym.replace(/USDT$/, ''))}</span>`
                + `<span class="${r.long ? 'down' : 'up'}">${r.long ? '롱 청산' : '숏 청산'}</span><span>${dvPx(r.px, dvDp([r.px]))}</span><span>${dvUsd(r.usd)}</span></div>`;
        }).join('') || `<div class="empty">${live ? '청산을 기다리는 중...' : '연결 중...'}</div>`;
    }

