    function liveChartFrame(box, feed, opts) {
        const symBox = opts && opts.onSymbol ? `<input class="rt-sym" value="${esc(opts.symbol || feed.sym)}" spellcheck="false" autocomplete="off" aria-label="이 칸의 종목" title="이 칸의 종목 바꾸기: 이름이나 티커를 치면 후보가 나온다. TradingView식 이름도 된다 — NYMEX:CL1! · CME_MINI:ES1! · TVC:US10Y · KRX:005930 · OANDA:XAUUSD · BINANCE:BTCUSDT.P · FRED:DGS10">` : '';
        box.innerHTML = `<div class="rt"><div class="rt-head">${symBox}<b>${esc(feed.label ? feed.label + ' 무기한' : feed.sym)}</b><span class="rt-px"></span><span class="rt-chg"></span>`
            + (opts && opts.swap ? `<button type="button" class="chip rt-swap" title="${esc(opts.swap.tip)}">${esc(opts.swap.label)}</button>` : '')
            + `<select class="rt-draw" title="차트 위에 그리기: 고른 뒤 차트에서 점을 찍는다. 그린 것은 끌어서 옮길 수 있다"><option value="">그리기</option>${DRAW_TOOLS.map(([id, name]) => `<option value="${id}">${name}</option>`).join('')}<option value="clear">모두 지우기</option></select>`
            + `<span class="rt-src dead">불러오는 중</span></div><div class="rt-body"></div></div>`;
        const head = box.querySelector('.rt-head'), body = box.querySelector('.rt-body'), say = (text, live) => { const n = head.querySelector('.rt-src'); n.textContent = text; n.className = 'rt-src ' + (live ? 'live' : 'dead'); };
        const symInput = head.querySelector('.rt-sym');
        if (symInput) bindCellSearch(symInput, opts.onSymbol);
        if (opts && opts.swap) head.querySelector('.rt-swap').onclick = () => opts.onSymbol(opts.swap.to);
        return {head, body, say};
    }
