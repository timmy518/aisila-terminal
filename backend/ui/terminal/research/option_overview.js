    function rsRenderOpt() {
        const d = rs.options;
        if (!d) { $('rs-opt').innerHTML = rs.optionsErr ? '<div class="empty">옵션 자료가 없습니다</div>' : '<div class="empty">불러오는 중...</div>'; return; }
        const t = optTotals(d.expiries), near = d.expiries.find((e) => e.dte > 0) || d.expiries[0], atm = optAtm(near, d.spot), pain = optMaxPain(near).strike, gex = optGex(d.expiries, d.spot);
        const share = (label, c, p) => { const call = c + p ? c / (c + p) * 100 : 50; return `<div>${label} <span style="float:right">콜 ${Math.round(call)} · 풋 ${Math.round(100 - call)}</span><div class="bar"><i style="width:${call}%"></i></div></div>`; };
        $('rs-opt-sub').textContent = `${optBasis(d)} · 가장 가까운 만기 ${monthDay(near.date)}`;
        $('rs-opt-sub').title = optTip(d);
        $('rs-opt').innerHTML = `<div class="kv">${kvCell('맥스 페인', usd(pain), '', `<em class="${tone(pain - d.spot)}">${pctText((pain / d.spot - 1) * 100, 1)}</em>`)}${kvCell('풋/콜 (거래량)', t.cVol ? (t.pVol / t.cVol).toFixed(2) : '–')}${kvCell('풋/콜 (미결제)', t.cOi ? (t.pOi / t.cOi).toFixed(2) : '–')}`
            + `${kvCell('옵션 거래량', big(t.cVol + t.pVol))}${kvCell('IV (30일)', d.iv30 ? d.iv30.toFixed(1) + '%' : '–')}${kvCell('기대 변동폭', atm ? `±${atm.pct.toFixed(1)}%` : '–')}</div>`
            + `<div class="rs-share">${share('거래량', t.cVol, t.pVol)}${share('미결제약정', t.cOi, t.pOi)}${share('프리미엄(자금)', t.cPrem, t.pPrem)}</div>`
            + `<div class="kv">${kvCell('콜 월', usd(gex.callWall, 0))}${kvCell('풋 월', usd(gex.putWall, 0))}${kvCell('감마 플립', gex.flip ? usd(gex.flip) : '범위 밖')}${kvCell('Net GEX', (gex.net < 0 ? '−$' : '$') + big(Math.abs(gex.net)), tone(gex.net))}</div>`;
    }
