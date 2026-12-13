    function opTerm(main, d) {
        const pts = d.expiries.map((e) => [e, optAtm(e, d.spot)]).filter(([, a]) => a && a.iv > 0), ivs = pts.map(([, a]) => a.iv * 100);
        const at = (days) => pts.length ? pts.reduce((a, b) => Math.abs(b[0].dte - days) < Math.abs(a[0].dte - days) ? b : a) : null, near = at(7), mid = at(30), far = at(180);
        const card = (label, p) => kvCell(label, p ? (p[1].iv * 100).toFixed(1) + '%' : '–', '', p ? `<em class="flat">${monthDay(p[0].date)} · ±${p[1].pct.toFixed(1)}%</em>` : '');
        const slope = near && far && near !== far ? (far[1].iv - near[1].iv) * 100 : null;
        main.innerHTML = `<div class="kv">${card('1주 안팎', near)}${card('1개월 안팎', mid)}${card('6개월 안팎', far)}${kvCell('기울기 (6개월 − 1주)', slope == null ? '–' : pctText(slope, 1).replace('%', '%p'), '', slope == null ? '' : `<em class="flat">${slope >= 0 ? '먼 만기가 더 높음 (평상시 모양)' : '가까운 만기가 더 높음 (단기 불안)'}</em>`)}</div>`
            + `<div class="legend"><span><i style="background:var(--text-accent)"></i>등가격 IV (왼쪽 축)</span><span><i style="background:var(--text-blue)"></i>그 만기까지의 기대 변동폭 (오른쪽 축)</span></div><div class="plot op-plot" id="op-p1"></div>`
            + `<div class="op-note">만기 ${pts.length}개 · 등가격 내재변동성 최저 ${ivs.length ? Math.min(...ivs).toFixed(1) : '–'}% ~ 최고 ${ivs.length ? Math.max(...ivs).toFixed(1) : '–'}% · 기대 변동폭은 등가격 콜+풋 가격으로 본 값 · 넘치면 마우스 휠로 좌우 이동</div>`;
        const days = new Map(pts.map(([e]) => [e.date, e.dte]));
        plot($('op-p1'), { xs: pts.map(([e]) => e.date), xFmt: monthDay, tipX: (v) => `${v} 만기 (${days.get(v) < 1 ? '오늘' : Math.round(days.get(v)) + '일 뒤'})`, yFmt: (v) => v.toFixed(1) + '%', y2Fmt: (v) => '±' + v.toFixed(1) + '%',
            minStep: 34, axisColor: { l: 'var(--text-accent)', r: 'var(--text-blue)' },
            series: [{ name: '기대 변동폭', color: 'var(--text-blue)', axis: 'r', width: 2, dots: true, ys: pts.map(([, a]) => a.pct) }, { name: '등가격 IV', color: 'var(--text-accent)', width: 2.5, dots: true, ys: ivs }] });
    }
