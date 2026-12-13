    function compareBuild() {
        const c = ws.compare, src = cmpSource(), unit = UNITS[c.unit];
        if (!src || !c.wins.length) return { spec: { xMode: 'number', xUnit: unit, panes: [] }, html: '<div class="cap">구간 대조: 오른쪽의 "구간 대조"에서 대상 자료를 고르고 구간을 추가하세요</div>' };
        const wins = c.wins.filter((w) => /^\d{4}-\d{2}-\d{2}$/.test(w.anchor)).map((w) => ({ win: w, ...cmpWindow(src, w) })), base = wins[0];
        const marks = [{ x: Number(base && base.win.shift) || 0, label: '기준일', color: '#888' }], rows = [], mapRows = [];
        const slopeOf = (w) => (w.x.length > 1 ? safe(() => F.stats.slopeOf(w.y, w.x)) : NaN), baseSlope = base ? slopeOf(base) : NaN;
        wins.forEach((w, i) => {
            const pair = i ? cmpPair(base, w) : null, n = w.x.length, slope = slopeOf(w), acc = n > 3 ? safe(() => 2 * F.stats.ols(w.y, [w.x, w.x.map((v) => v * v)]).beta[2]) : NaN, reach = i ? (baseSlope - slope) / acc : NaN;
            rows.push([w.win.name, n ? `${F.dayText(w.days[0])} ~ ${F.dayText(w.days[n - 1])}` : '값 없음', n, slope, acc, pair ? pair.n : '', pair && pair.slopeA ? pair.slopeB / pair.slopeA * 100 : '', pair ? pair.level : '', pair ? pair.change : '', i ? (isFinite(reach) && reach > 0 ? reach : '–') : '']);
        });
        if (c.event && /^\d{4}-\d{2}-\d{2}$/.test(c.event) && base) {  // 기준 구간의 날짜를 다른 구간의 날짜로 옮긴다: 같은 가로 위치에 오는 날
            const at = elapsed(base.anchor, F.toDay(c.event), c.unit) + (Number(base.win.shift) || 0);
            marks.push({ x: at, label: `${c.event} (${base.win.name})`, row: 1 });
            wins.forEach((w, i) => { if (i) mapRows.push([w.win.name, F.dayText(addPeriods(w.anchor, at - (Number(w.win.shift) || 0), c.unit)), +(at - (Number(w.win.shift) || 0)).toFixed(2)]); });
        }
        const spec = { xMode: 'number', xUnit: unit, marks,
            panes: [{ log: { l: !!c.log }, series: wins.map((w) => ({ name: `${w.win.name} (${w.win.anchor}${Number(w.win.shift) ? `, 이동 ${w.win.shift}` : ''})`, color: w.win.color, type: 'line', width: 2, axis: 'l', x: w.x, y: w.y })) }] };
        let html = tableHtml({ cols: ['구간', '기간', '관측 수', `기울기 (${unit}당)`, '가속도', '겹친 관측 수', '기울기 비율 %', '수준 상관', '증감 상관', `기준 기울기에 닿기까지 (${unit})`], rows }, `구간 대조 · ${MODES.find((m) => m[0] === c.mode)[1]} · 비율과 상관은 첫 구간(기준)과 겹치는 부분으로, 닿기까지는 지금의 가속도가 이어진다고 보고 계산`);
        if (mapRows.length) html += tableHtml({ cols: ['구간', `${c.event}에 대응하는 날짜`, `그 구간 기준일부터 (${unit})`], rows: mapRows }, '날짜 대입');
        return { spec, html };
    }
