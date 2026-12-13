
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

