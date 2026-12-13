
    // 진단 항목마다 근거가 되는 작은 그림을 오른쪽 같은 자리에 같은 크기로 붙인다:
    // 비율 추이선(60거래일), 회의별 예상 금리 경로, 상승·하락 종목 막대
    function partExtra(key) {
        const series = macro.gauges && macro.gauges.spark[key], b = macro.breadth, path = macro.fomc && macro.fomc.path;
        if (series) return `<span class="trend" title="${TREND_LABEL[key]} · 60거래일">${sparkline(series, series[series.length - 1] >= series[0] ? 'up' : 'down')}</span>`;
        if (key === 'rate' && path && path.length > 1) {
            const rates = [path[0].before].concat(path.map((p) => p.after)), rising = rates[rates.length - 1] > rates[0];
            return `<span class="trend" title="회의별 예상 기준금리 ${rates[0].toFixed(2)}% → ${rates[rates.length - 1].toFixed(2)}%">${sparkline(rates, rising ? 'down' : 'up')}</span>`;  // 금리가 오르는 쪽이 시장에는 부담이라 빨강
        }
        if (key !== 'breadth' || !b) return '';
        return `<span class="trend" title="S&P 500 상승 ${b.adv} · 보합 ${b.total - b.adv - b.dec} · 하락 ${b.dec} 종목"><span class="breadth-bar"><i style="width:${b.adv / b.total * 100}%;background:var(--text-up)"></i>`
            + `<i style="width:${(b.total - b.adv - b.dec) / b.total * 100}%;background:#555"></i><i style="flex:1;background:var(--text-down)"></i></span></span>`;
    }

    function renderScore() {
        const s = macro && macro.score && macro.score[scorePeriod];
        if (!s) { $('score').innerHTML = noData; return; }
        $('score').innerHTML = `<div class="score-head"><span class="num">${s.total.toFixed(2)}<small> / 5</small></span><span class="lbl ${s.label === '강세' ? 'up' : s.label === '약세' ? 'down' : ''}">${s.label}</span>`
            + `<div class="fg-bar"><i style="left:${(s.total - 1) / 4 * 100}%"></i></div><div class="g-note" style="margin-top:6px" title="단순 규칙으로 현재 상태를 요약한 것이며 예측이 아닙니다">항목별 1~5점의 평균 · 현재 상태 요약이며 예측이 아닙니다</div></div>`
            + s.parts.map((p) => {
                const extra = partExtra(p.key), inline = extra.startsWith('<span') ? extra : '';
                return `<div class="score-part">${inline}<span class="nm">${esc(p.name)}</span><span class="badge ${SCORE_CLASS[p.score]}">${SCORE_LABEL[p.score]} ${p.score}/5</span><p>${esc(p.text)}</p>${inline ? '' : extra}</div>`;
            }).join('');
    }
