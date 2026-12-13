    function rsRenderShort() {
        const s = rs.summary, sh = rs.short, st = s && s.short;
        if (!s && !sh) { $('rs-short').innerHTML = rs.summaryErr && rs.shortErr ? noData : '<div class="empty">불러오는 중...</div>'; return; }
        const change = st && st.shares && st.prior ? (st.shares / st.prior - 1) * 100 : null;
        let html = st ? `<div class="kv">${kvCell('공매도 비중 (유통주식 대비)', st.pctFloat != null ? (st.pctFloat * 100).toFixed(2) + '%' : '–')}${kvCell('공매도 잔고', big(st.shares), '', change == null ? '' : `<em class="${tone(-change)}">전월 대비 ${pctText(change, 1)}</em>`)}`
            + `${kvCell('소진일 (days to cover)', st.days != null ? st.days.toFixed(2) + '일' : '–')}</div>` : '';
        const table = sh && sh.table.length ? sh.table : null, daily = sh && sh.daily.length ? sh.daily : null;
        if (table) html += `<div class="legend"><span>공매도 잔고 추이 (2주마다)</span><span><i style="background:var(--text-accent)"></i>잔고</span><span><i style="background:#888"></i>소진일 (오른쪽)</span></div><div class="plot" id="rs-short-plot"></div>`;
        if (daily) html += `<div class="legend"><span>일별 공매도 거래 비율</span><span><i style="background:var(--text-blue);height:8px;opacity:.45"></i>비율</span><span><i style="background:var(--text-bright)"></i>추이</span></div><div class="plot" id="rs-shortday-plot"></div><div class="op-note">FINRA 보고분(장외·대체거래소) 기준 · 그날 거래 중 공매도로 체결된 비율이며 잔고와는 다른 지표입니다</div>`;
        $('rs-short-sub').textContent = st && st.date ? `잔고 기준일 ${dateText(st.date)}` : '';
        $('rs-short').innerHTML = html || noData;
        if (table) plot($('rs-short-plot'), { xs: table.map((r) => r.date), xFmt: monthDay, tipX: (v) => v, yFmt: big, y2Fmt: (v) => v.toFixed(1) + '일', series: [
            { name: '공매도 잔고', color: 'var(--text-accent)', width: 2, dots: true, ys: table.map((r) => r.shares) }, { name: '소진일', color: '#888', dash: true, axis: 'r', ys: table.map((r) => r.days) }] });
        if (daily) plot($('rs-shortday-plot'), { xs: daily.map((r) => r.date), xFmt: monthDay, tipX: (v) => v, yFmt: (v) => v.toFixed(0) + '%', zero: true,
            series: [{ type: 'bar', name: '공매도 비율', color: 'var(--text-blue)', opacity: 0.45, ys: daily.map((r) => r.total ? r.short / r.total * 100 : null) },
                { color: 'var(--text-bright)', width: 2, dots: true, ys: daily.map((r) => r.total ? r.short / r.total * 100 : null) }] });
    }
