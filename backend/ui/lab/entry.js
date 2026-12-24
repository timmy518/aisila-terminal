// 랩 탭의 화면. 자료 목록(왼쪽) · 차트와 결과(가운데) · 공식/구간 대조/내 공식/저장(오른쪽)을 묶는다.
// 공식 계산은 lab_formula.js(LabFormula), 그림은 lab_chart.js(LabChart)가 한다. terminal.html의 $, esc, getJSON, chips, placeTip을 같이 쓴다.
//
// 작업판(ws)의 모양 — 이 통째로 저장되고 불러와진다:
//   items   : 자료와 공식 결과. { id, var(식에서 부르는 이름 A, B…), kind: 'data' | 'formula', key 또는 expr, name, show, type, pane, axis, color }
//   logs    : 로그 축을 켠 칸. { '1l': true, '2r': true } (칸 번호 + 왼쪽 l / 오른쪽 r)
//   fns     : 커스텀 공식 정의들. '이름(a, b) = 식'
//   compare : 구간 대조 설정. { on, target, unit: 'M' | 'W' | 'D', how, mode, before, after, wins: [{ name, anchor, shift, color }], event }
//   view    : 보기 설정 (2026-10-11). { on, kind: 'scatter' | 'hist' | 'curve' | 'corr', x, y, what: 'value' | 'ret', bins, curve: 'A=0.25, B=2…', dates: '2026-10-10, …', vars: 'A, B, C' }
//   붙여 넣은 자료는 items에 series: { t, v }를 같이 둔다 (key는 'paste:이름'). 서버에서 받지 않는다
const Lab = (() => {
    'use strict';
/* @include lab/workspace.js */
/* @include lab/data.js */
/* @include lab/axes.js */
/* @include lab/panes.js */
/* @include lab/inputs.js */
/* @include lab/evaluate.js */
/* @include lab/items.js */
/* @include lab/catalog_view.js */
/* @include lab/catalog.js */
/* @include lab/paste.js */
/* @include lab/actions.js */
/* @include lab/toolbar.js */
/* @include lab/candles.js */
/* @include lab/chart.js */
/* @include lab/results.js */
/* @include lab/sidebar.js */
/* @include lab/selections.js */
/* @include lab/library.js */
/* @include lab/saved.js */
/* @include lab/views/data.js */
/* @include lab/views/scatter.js */
/* @include lab/views/histogram.js */
/* @include lab/views/curve.js */
/* @include lab/views/correlation.js */
/* @include lab/views.js */
/* @include lab/display.js */
/* @include lab/periods.js */
/* @include lab/similarity.js */
/* @include lab/comparison.js */
/* @include lab/comparison_form.js */
/* @include lab/compare_panel.js */
/* @include lab/catalog_request.js */
/* @include lab/start.js */
    return { start, state: () => ({ ws, data, values, errors, chart, cmp }), addData, addFormula, addPublicSeries, refresh, openWorkspace };
})();
