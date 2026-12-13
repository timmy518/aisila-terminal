    function opSummary(main, d) {
        const t = optTotals(d.expiries), near = d.expiries.find((e) => e.dte > 0) || d.expiries[0], atm = optAtm(near, d.spot), pain = optMaxPain(near), gex = optGex(d.expiries, d.spot);
        const ratio = (a, b) => b ? (a / b).toFixed(2) : '–', share = (a, b) => a + b ? `콜 ${Math.round(a / (a + b) * 100)} · 풋 ${Math.round(b / (a + b) * 100)}` : '–';
        main.innerHTML = `<div class="kv">`
            + kvCell('IV (30일)', d.iv30 ? d.iv30.toFixed(1) + '%' : '–', '', d.iv30Change ? `<em class="${tone(d.iv30Change)}">${pctText(d.iv30Change, 1).replace('%', '%p')}</em>` : '')
            + kvCell('옵션 거래량', big(t.cVol + t.pVol), '', `<em class="flat">${share(t.cVol, t.pVol)}</em>`) + kvCell('미결제약정', big(t.cOi + t.pOi), '', `<em class="flat">${share(t.cOi, t.pOi)}</em>`)
            + kvCell('풋/콜 (거래량)', ratio(t.pVol, t.cVol)) + kvCell('풋/콜 (미결제)', ratio(t.pOi, t.cOi)) + kvCell('프리미엄(자금)', '$' + big(t.cPrem + t.pPrem), '', `<em class="flat">${share(t.cPrem, t.pPrem)}</em>`)
            + kvCell(`맥스 페인 ${monthDay(near.date)}`, usd(pain.strike), '', `<em class="${tone(pain.strike - d.spot)}">${pctText((pain.strike / d.spot - 1) * 100)}</em>`)
            + kvCell(`기대 변동폭 ${monthDay(near.date)}`, atm ? `±${usd(atm.move)}` : '–', '', atm ? `<em class="flat">±${atm.pct.toFixed(2)}%</em>` : '')
            + kvCell('콜 월', usd(gex.callWall)) + kvCell('풋 월', usd(gex.putWall)) + kvCell('감마 플립', gex.flip ? usd(gex.flip) : '범위 밖') + kvCell('Net GEX (1% 당)', (gex.net < 0 ? '−$' : '$') + big(Math.abs(gex.net)), tone(gex.net))
            + `</div><div class="op-split"><div><div class="legend"><span>만기별 거래량</span><span><i style="background:${C_CALL}"></i>콜</span><span><i style="background:${C_PUT}"></i>풋</span></div><div class="plot op-plot" id="op-p1"></div></div>`
            + `<div><div class="legend"><span>만기별 미결제약정</span><span><i style="background:${C_CALL}"></i>콜</span><span><i style="background:${C_PUT}"></i>풋</span></div><div class="plot op-plot" id="op-p2"></div></div></div>`
            + `<div class="op-note">맥스 페인·기대 변동폭은 가장 가까운 만기 기준 · 감마 수치는 딜러가 콜은 매수, 풋은 매도했다고 가정한 추정치입니다</div>`;
        const xs = d.expiries.map((e) => e.date), series = (i) => [{ type: 'bar', name: '콜', color: C_CALL, ys: d.expiries.map((e) => optSum(e.calls, (r) => r[i])) }, { type: 'bar', name: '풋', color: C_PUT, ys: d.expiries.map((e) => optSum(e.puts, (r) => r[i])) }];
        plot($('op-p1'), { xs, series: series(4), xFmt: monthDay, yFmt: big, zero: true });
        plot($('op-p2'), { xs, series: series(5), xFmt: monthDay, yFmt: big, zero: true });
    }
