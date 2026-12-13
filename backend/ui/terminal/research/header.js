    // 시세와 장중 거래량만 주기적으로 다시 받는다
    async function rsRefresh() {
        const mine = rsSeq, base = `/api/mkt/stock/${encodeURIComponent(rsSym)}`;
        const [summary, intraday] = await Promise.all([getJSON(base), getJSON(base + '/intraday').catch(() => null)]);
        if (mine !== rsSeq) return;
        const recovered = !rs.summary;
        rs.summary = summary; delete rs.summaryErr;
        if (intraday) rs.intraday = intraday;
        if (recovered) { rsRenderInfo(); rsChart(); if (!rsKorean(rsSym)) rsRenderShort(); }
        rsRenderHead(); rsRenderVol(); rsRenderTarget();
    }

    function rsRenderHead() {
        const s = rs.summary;
        if (!s) { $('rs-head').innerHTML = `<div class="empty">${rs.summaryErr ? `${esc(rsSym)} 종목 자료를 받지 못했습니다. 종목코드와 거래소를 확인해 주세요.` : `${esc(rsSym)} 불러오는 중...`}</div>`; return; }
        const range = (lo, hi) => lo != null && hi != null && hi > lo ? `<b>${rsMoney(lo)}</b><span class="rs-range"><i style="left:${Math.max(0, Math.min(100, (s.price - lo) / (hi - lo) * 100)).toFixed(0)}%"></i></span><b>${rsMoney(hi)}</b>` : '<b>–</b>';
        const ext = s.extPrice ? `<small>${s.extKind === 'pre' ? '프리마켓' : '시간외'} ${rsMoney(s.extPrice)} <span class="${tone(s.extPct)}">${pctText(s.extPct)}</span></small>` : '';
        $('rs-head').innerHTML = `<div class="rs-name"><b>${esc(s.ko || s.name)}</b><span>${esc(s.sym)}</span><small>${esc([s.ko ? s.name : '', s.exchange, s.sector, s.industry].filter(Boolean).join(' · '))}</small></div>`
            + `<div class="rs-price"><b id="rs-px">${rsMoney(s.price)}</b><span id="rs-chg" class="${tone(s.pct)}">${s.change > 0 ? '+' : ''}${(s.change || 0).toFixed(2)} (${pctText(s.pct)})</span> <span class="tag flat">${RS_STATE[s.state] || ''}</span><span id="rs-ext">${ext}</span></div>`
            + `<div class="rs-facts"><div><small>1일 범위</small>${range(s.dayLow, s.dayHigh)}</div><div><small>거래량</small><b>${big(s.volume)}</b><span class="flat">평균 ${big(s.avgVolume)}</span></div>`
            + `<div><small>52주 범위</small>${range(s.lo52, s.hi52)}</div><div><small>시가총액</small><b>${rsAmount(s.marketCap)}</b><span class="flat">추정 거래대금 ${rsAmount(s.volume != null && s.price != null ? s.volume * s.price : null)}</span></div></div>`;
    }

