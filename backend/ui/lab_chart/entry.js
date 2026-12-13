// 랩 탭의 차트: 여러 칸(위아래)에 자료를 겹쳐 그린다. 캔버스에 직접 그리며 다른 라이브러리를 쓰지 않는다.
//
//   const chart = new LabChart(상자 요소);
//   chart.set({ xMode: 'date' | 'number', xUnit: '개월', panes: [{ log: { l: false, r: false }, weight: 2, series: [
//       { name, color, type: 'line' | 'area' | 'step' | 'bar' | 'candle' | 'dots', axis: 'l' | 'r' | 'l2' | 'r2' | 'l3' … (몇 개든), width, x: [...], y: [...], o, h, l } ] }], marks: [{ x, label, color }] });
//   축: 한 칸에 왼쪽·오른쪽 몇 개든 (10-28 사용자 "하나의 창에서 다수의 지표를 겹쳐서" · "사용자 의향에 따라 더늘어나게") — 2번째부터는 바깥쪽으로 한 줄씩 더 붙고(많으면 줄 폭을 34px까지 줄임), 눈금 글자는 그 축 자료의 색.
//   log 는 { l, r, l2, … } — 없는 축은 같은 쪽 첫 축(l·r)의 설정을 따른다.
//   chart.fit();                      // 전체가 보이게
//   chart.onHover = (정보, 마우스 이벤트) => {};   // 정보: { label, rows: [{ name, color, text }] } 또는 null
//
// 가로축: 'date'는 날짜 수(1970-01-01부터)이고, 자료가 있는 날만 차례로 늘어놓는다(주말·휴일 빈칸 없음). 'number'는 숫자 그대로(경과 기간 등).
// 조작: 마우스 휠로 가로 확대·축소, 끌어서 이동, 두 번 누르면 전체 보기. 세로축은 보이는 구간에 맞춰진다.
(function (root) {
    'use strict';
/* @include lab_chart/format.js */
/* @include lab_chart/ticks.js */
/* @include lab_chart/canvas.js */
/* @include lab_chart/viewport.js */
/* @include lab_chart/series.js */
/* @include lab_chart/ranges.js */
/* @include lab_chart/draw.js */
    P.snap = function (p) { return this.spec.xMode === 'date' ? Math.max(0, Math.min(this.xs.length - 1, Math.round(p))) : p; };
    P.xLabel = function (p) { return this.spec.xMode === 'date' ? dayText(this.xs[Math.round(p)]) : `${(+p.toFixed(2)).toLocaleString('en-US')}${this.spec.xUnit || ''}`; };
    P.xTicks = function (width) {
        const [v0, v1] = this.view, room = Math.max(2, Math.floor(width / 78));
        if (this.spec.xMode !== 'date') return niceTicks(v0, v1, room).map((v) => ({ pos: v, label: `${+v.toFixed(6)}${this.spec.xUnit || ''}` }));
        const a = Math.max(0, Math.ceil(v0)), b = Math.min(this.xs.length - 1, Math.floor(v1)), out = [];
        if (b < a) return out;
        const ym = (d) => { const x = new Date(d * 86400000); return [x.getUTCFullYear(), x.getUTCMonth()]; }, [y0, m0] = ym(this.xs[a]), [y1, m1] = ym(this.xs[b]), months = (y1 - y0) * 12 + (m1 - m0) + 1;
        const sparse = b > a && (this.xs[b] - this.xs[a]) / (b - a) >= 25, name = (d) => (sparse ? dayText(d).slice(0, 7) : dayText(d).slice(5));  // 월별·분기별 자료는 연-월로 적는다
        if (b - a + 1 <= room) { for (let i = a; i <= b; i++) out.push({ pos: i, label: name(this.xs[i]) }); return out; }
        if (months <= 2) { const step = Math.ceil((b - a + 1) / room); for (let i = a; i <= b; i += step) out.push({ pos: i, label: name(this.xs[i]) }); return out; }
        const mStep = [1, 2, 3, 6].find((s) => months / s <= room), yStep = mStep ? 0 : [1, 2, 5, 10, 20, 50].find((s) => (y1 - y0 + 1) / s <= room) || 100;
        let prev = a > 0 ? ym(this.xs[a - 1]) : null;
        for (let i = a; i <= b; i++) { const cur = ym(this.xs[i]);  // 달(또는 해)이 바뀌는 첫 칸에 눈금을 둔다
            if (prev && (cur[0] !== prev[0] || cur[1] !== prev[1])) { if (mStep) { if (cur[1] % mStep === 0) out.push({ pos: i, label: cur[1] === 0 ? String(cur[0]) : `${cur[1] + 1}월` }); } else if (cur[0] !== prev[0] && cur[0] % yStep === 0) out.push({ pos: i, label: String(cur[0]) }); }
            prev = cur; }
        return out;
    };
    // 마우스가 가리키는 자리의 값들 (풍선에 쓴다)
    P.hoverInfo = function () {
        if (!this.hover || !this.count()) return null;
        const pr = this.plotRect(); if (this.hover.x < pr.x || this.hover.x > pr.x + pr.w) return null;
        const p = this.snap(this.view[0] + (this.hover.x - pr.x) / pr.w * (this.view[1] - this.view[0])), rows = [];
        this.spec.panes.forEach((pane) => pane.series.forEach((s) => {
            let k = lowerBound(s._pos, p + 1e-9) - 1;  // 그 자리 또는 바로 앞의 값
            if (this.spec.xMode !== 'date' && k + 1 < s._pos.length && (k < 0 || Math.abs(s._pos[k + 1] - p) < Math.abs(s._pos[k] - p))) k++;
            if (k < 0) return;
            const i = s._idx[k], q = pane._ranges && pane._ranges[axisOf(s)], span = q ? q.hi - q.lo : null;
            rows.push({ name: s.name, color: s.color, text: s.type === 'candle' && s.o ? `시 ${fmt(s.o[i], span)} 고 ${fmt(s.h[i], span)} 저 ${fmt(s.l[i], span)} 종 ${fmt(s.y[i], span)}` : fmt(s.y[i], span), value: s.y[i] });
        }));
        return { label: this.xLabel(p), rows };
    };
    LabChart.fmt = fmt;
    LabChart.axisName = axisName; LabChart.axisOf = axisOf;
    root.LabChart = LabChart;
})(window);
