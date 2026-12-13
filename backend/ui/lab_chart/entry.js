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
/* @include lab_chart/drawing/candles.js */
/* @include lab_chart/drawing/bars.js */
/* @include lab_chart/drawing/lines.js */
/* @include lab_chart/drawing/series.js */
/* @include lab_chart/drawing/scale.js */
/* @include lab_chart/drawing/grid.js */
/* @include lab_chart/drawing/marks.js */
/* @include lab_chart/drawing/legend.js */
/* @include lab_chart/drawing/crosshair.js */
/* @include lab_chart/draw.js */
/* @include lab_chart/labels.js */
/* @include lab_chart/hover.js */
    LabChart.fmt = fmt;
    LabChart.axisName = axisName; LabChart.axisOf = axisOf;
    root.LabChart = LabChart;
})(window);
