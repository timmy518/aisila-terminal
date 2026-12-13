
    function rsRenderShortKr() {
        const d = rs.short, box = $('rs-short');
        if (!d) { box.innerHTML = `<div class="empty">${esc(rs.shortErr || '불러오는 중...')}</div>`; return; }
        const daily = d.daily || [], lend = d.lend || [], why = d.why || {};
        const last = daily[daily.length - 1], bal = lend[lend.length - 1], before = lend[lend.length - 2];
        const pct = (v) => v == null ? '–' : (v * 100).toFixed(2) + '%';
        const recent = daily.slice(-20).map((r) => r.amtRate).filter((v) => v != null);
        const avg = recent.length ? recent.reduce((a, b) => a + b, 0) / recent.length : null;
        const balChange = bal && before && bal.bal != null && before.bal ? (bal.bal / before.bal - 1) * 100 : null;
        $('rs-short-sub').textContent = last ? `기준일 ${last.date.replace(/-/g, '.')} · 토스증권` : '';
        if (!daily.length && !lend.length && !why.short && !why.lend) { box.innerHTML = '<div class="empty">표시할 공매도 자료가 없습니다</div>'; return; }
        let html = `<div class="kv">${kvCell('공매도 비중 (거래대금)', pct(last && last.amtRate), '', last && last.volRate != null ? `<em class="flat">거래량 ${pct(last.volRate)}</em>` : '')}`
            + kvCell(`최근 ${recent.length && recent.length < 20 ? recent.length : 20}일 평균 비중`, pct(avg))
            + kvCell('공매도 거래대금', last ? rsAmount(last.amt) : '–', '', last && last.vol != null ? `<em class="flat">${big(last.vol)}주</em>` : '')
            + kvCell('대차잔고', bal && bal.bal != null ? big(bal.bal) + '주' : '–', '', (bal && bal.balAmt != null ? `<em class="flat">${rsAmount(bal.balAmt)}</em>` : '')
                + (balChange == null ? '' : `<em class="${tone(-balChange)}">전일 대비 ${pctText(balChange, 1)}</em>`)) + '</div>';
        html += daily.length ? '<div class="legend"><span>일별 공매도 비중 (거래대금 기준)</span><span><i style="background:var(--text-blue);height:8px;opacity:.45"></i>비중</span><span><i style="background:var(--text-bright)"></i>추이</span></div><div class="plot" id="rs-shortday-plot"></div>'
            : `<div class="empty">공매도 동향: ${esc(why.short || '자료 없음')}</div>`;
        html += lend.length ? '<div class="legend"><span>대차잔고 추이</span><span><i style="background:var(--text-accent)"></i>잔고 (주)</span></div><div class="plot" id="rs-short-plot"></div>'
            : `<div class="empty">대차거래: ${esc(why.lend || '자료 없음')}</div>`;
        box.innerHTML = html + '<div class="op-note">토스증권 Open API 기준 · 그날 값은 저녁에 들어옵니다 · 비중은 시간외·애프터마켓까지 넣은 그날 전체 거래 대비라 KRX 화면 숫자와 조금 다를 수 있습니다'
            + ' · 대차잔고는 헤지 등 공매도가 아닌 목적으로 빌린 주식도 들어 있어 KRX 공매도 순보유잔고(이틀 늦게 공개)와 다른 값입니다</div>';
        if (daily.length) plot($('rs-shortday-plot'), { xs: daily.map((r) => r.date), xFmt: monthDay, tipX: (v) => v, yFmt: (v) => v.toFixed(1) + '%', zero: true,
            series: [{ type: 'bar', name: '공매도 비중', color: 'var(--text-blue)', opacity: 0.45, ys: daily.map((r) => r.amtRate == null ? null : r.amtRate * 100) },
                { color: 'var(--text-bright)', width: 2, dots: true, ys: daily.map((r) => r.amtRate == null ? null : r.amtRate * 100) }] });
        if (lend.length) plot($('rs-short-plot'), { xs: lend.map((r) => r.date), xFmt: monthDay, tipX: (v) => v, yFmt: big,
            series: [{ name: '대차잔고', color: 'var(--text-accent)', width: 2, dots: true, ys: lend.map((r) => r.bal) }] });
    }

