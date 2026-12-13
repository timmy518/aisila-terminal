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
/* @include lab/catalog.js */
/* @include lab/paste.js */
/* @include lab/actions.js */
/* @include lab/toolbar.js */
/* @include lab/candles.js */
/* @include lab/chart.js */
/* @include lab/results.js */
/* @include lab/sidebar.js */
/* @include lab/selections.js */
/* @include lab/saved.js */
/* @include lab/views.js */
/* @include lab/display.js */
/* @include lab/periods.js */
/* @include lab/similarity.js */
/* @include lab/comparison.js */
/* @include lab/compare_panel.js */

    // ---------------------------------------------------------------- 시작
    function start(root) {
        root.innerHTML = `<div class="panel"><div class="panel-title">자료 <span class="sub" id="lab-count"></span></div>`
            + `<div class="panel-body" id="lab-items"></div><div class="lab-subhead">＋ 자료 추가 <small>목록에서 고르기 · 찾기 · 코드 · 붙여 넣기</small></div>`
            + `<div id="lab-catbox" style="display:flex;flex-direction:column;flex:1;min-height:0"></div></div>`
            + `<div class="panel"><div class="panel-title">랩 <span class="sub" id="lab-sub"></span></div><div class="lab-bar"><span id="lab-period"></span><span id="lab-logs"></span></div><div id="lab-chart"></div><div id="lab-results"></div></div>`
            + `<div class="panel"><div class="panel-title">도구 <span class="right" id="lab-side"></span></div><div class="lab-side" id="lab-sidebox"></div></div>`;
        chart = new LabChart(el('lab-chart'));
        chart.onHover = onHover;
        chips('lab-period', [['1', '1년'], ['3', '3년'], ['5', '5년'], ['10', '10년'], ['0', '전체']], '0', (v) => setPeriod(Number(v)));
        renderSideTabs();
        const loadCatalog = () => getJSON('/api/mkt/lab/catalog').then((c) => { catalog = c; renderCatalog(); }).catch(() => { msg = '자료 목록을 받지 못했습니다'; renderCatalog(); });
        renderCatalog(); loadCatalog();  // 자료 고르기는 처음부터 열어 둔다 (10-28)
        el('lab-items').addEventListener('click', onItems); el('lab-items').addEventListener('change', onItems);
        el('lab-catbox').addEventListener('click', onCatalogClick); el('lab-catbox').addEventListener('input', onCatalogInput);
        el('lab-catbox').addEventListener('keydown', (ev) => { if (ev.key === 'Enter' && ev.target.id === 'lab-key' && ev.target.value.trim()) { addData(ev.target.value); if (!msg) { ev.target.value = ''; renderItems(); } } });
        el('lab-logs').addEventListener('click', (ev) => { const k = ev.target.dataset.log; if (k) { ws.logs[k] = !ws.logs[k]; refresh(); } });
        el('lab-sidebox').addEventListener('click', (ev) => {
            if (ev.target.dataset.a === 'win-color') { const w = ws.compare.wins[Number(ev.target.dataset.i)]; w.color = COLORS[(COLORS.indexOf(w.color) + 1) % COLORS.length]; return refresh(); }
            if (ev.target.dataset.view) { ws.view.kind = ev.target.dataset.view; renderView(el('lab-sidebox')); if (ws.view.on) refresh(); else save(); return; }
            onSide(ev);
        });
        el('lab-sidebox').addEventListener('input', (ev) => { if (side === 'compare' && ev.target.type === 'range') onCompareInput(ev); });
        el('lab-sidebox').addEventListener('change', (ev) => { if (side === 'compare' && ev.target.type !== 'range') onCompareInput(ev); else if (side === 'view') onViewInput(ev); });
        let stored = null; try { stored = JSON.parse(localStorage.getItem('labWs') || 'null'); } catch (e) { /* 깨진 저장분은 버린다 */ }
        openWorkspace(stored && Array.isArray(stored.items) ? stored : blank());
    }
    return { start, state: () => ({ ws, data, values, errors, chart, cmp }), addData, addFormula, refresh, openWorkspace };
})();
