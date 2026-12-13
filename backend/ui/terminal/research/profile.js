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

    function rsRenderInfo() {
        const s = rs.summary;
        if (!s) { $('rs-info').innerHTML = rs.summaryErr ? noData : ''; return; }
        const growth = (v) => v == null ? '' : `<em class="${tone(v)}">${pctText(v * 100, 1)} YoY</em>`;
        $('rs-info-sub').textContent = s.earningsDate ? `다음 실적 발표 ${dateText(s.earningsDate)}` : '';
        $('rs-info').innerHTML = `<div class="kv">${kvCell('PER', s.pe ? s.pe.toFixed(2) : '–', '', s.forwardPe ? `<em class="flat">예상 ${s.forwardPe.toFixed(1)}</em>` : '')}${kvCell('EPS', s.eps != null ? rsMoney(s.eps) : '–', '', growth(s.epsGrowth))}`
            + `${kvCell('매출 (12개월)', rsAmount(s.revenue), '', growth(s.revenueGrowth))}${kvCell('배당수익률', s.dividendYield ? (s.dividendYield * 100).toFixed(2) + '%' : '–', '', s.dividendRate ? `<em class="flat">연 ${rsMoney(s.dividendRate)}</em>` : '')}`
            + `${kvCell('베타', s.beta ? s.beta.toFixed(2) : '–')}</div>`;
        const rows = rsFin === 'years' && s.years && s.years.length ? s.years : s.quarters;
        if (!rows.length) return;
        const pick = s.years && s.years.length ? `<span><button type="button" class="chip${rows === s.quarters ? ' on' : ''}" data-fin="quarters">분기</button><button type="button" class="chip${rows === s.years ? ' on' : ''}" data-fin="years">연간</button></span>` : '';
        const first = rows[0].revenue, last = rows[rows.length - 1].revenue, trend = first && last ? (last / first - 1) * 100 : null;
        $('rs-info').innerHTML += `<div class="legend">${pick}<span><i style="background:var(--text-accent);height:8px;opacity:.45"></i>매출</span><span><i style="background:var(--text-bright)"></i>매출 추이</span>`
            + `<span><i style="background:var(--text-blue)"></i>순이익 (오른쪽)</span>${trend == null ? '' : `<span>기간 중 매출 <b class="${tone(trend)}" style="font-weight:normal">${pctText(trend, 1)}</b></span>`}</div><div class="plot" id="rs-rev"></div>`;
        plot($('rs-rev'), { xs: rows.map((q) => q.q), yFmt: rsAmount, y2Fmt: rsAmount, zero: true, series: [
            { type: 'bar', name: '매출', color: 'var(--text-accent)', opacity: 0.45, ys: rows.map((q) => q.revenue) },
            { color: 'var(--text-bright)', width: 2, dots: true, ys: rows.map((q) => q.revenue) },
            { name: '순이익', color: 'var(--text-blue)', axis: 'r', dots: true, ys: rows.map((q) => q.earnings) }] });
    }

