// 랩 탭 공식 2단계 (2026-10-11): 검정 · 시계열 · 성과·위험 · 기술지표 · 채권. lab_formula.js의 def()로 공식을 더하므로 화면의 공식 목록에 저절로 나온다.
// 화면 없이도 돌아간다: node에서 require('./lab_formula2.js')로 시험할 수 있다.
(function (root) {
    'use strict';
/* @include lab_formula2/returns.js */
/* @include lab_formula2/distributions.js */
/* @include lab_formula2/tests.js */
/* @include lab_formula2/stationarity.js */
/* @include lab_formula2/filters.js */
/* @include lab_formula2/forecast.js */
/* @include lab_formula2/performance.js */
/* @include lab_formula2/technical.js */

    // ---------------------------------------------------------------- 채권 (금리는 % 단위)
    const C10 = '채권';
    const price = (y, c, T, f) => { const n = Math.round(T * f), r = y / 100 / f, cp = c / 100 / f * 100; let p = 0; for (let k = 1; k <= n; k++) p += cp / (1 + r) ** k; return p + 100 / (1 + r) ** n; };
    def('bondprice', '채권가격', C10, '액면 100 기준 가격 (만기수익률·표면금리 %, 만기 년, 연 이자 횟수)', ['n:만기수익률', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (y, c, T, f) => price(y, c, T, f));
    def('ytm', '만기수익률', C10, '가격(액면 100 기준)에서 거꾸로 구한 만기수익률 (%)', ['n:가격', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (p, c, T, f) => { let lo = -5, hi = 100; for (let i = 0; i < 100; i++) { const mid = (lo + hi) / 2; if (price(mid, c, T, f) > p) lo = mid; else hi = mid; } return (lo + hi) / 2; });
    def('mduration', '수정듀레이션', C10, '금리 1%p 변화에 대한 가격 변화율의 근사 (년)', ['n:만기수익률', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (y, c, T, f) => { const h = 0.01; return -(price(y + h, c, T, f) - price(y - h, c, T, f)) / (2 * h) / price(y, c, T, f) * 100; });
    def('convexity', '컨벡시티', C10, '듀레이션으로 설명되지 않는 가격 곡률', ['n:만기수익률', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (y, c, T, f) => { const h = 0.01, p = price(y, c, T, f); return (price(y + h, c, T, f) + price(y - h, c, T, f) - 2 * p) / (p * (h / 100) ** 2); });
    def('pardur', '액면채권듀레이션', C10, '그 금리로 발행된 액면 채권의 수정듀레이션 흐름 (금리 자료, 만기 년)', ['s:금리', 'n:만기년=10', 'n:연횟수=2'], 'series', (s, T, f) => map(s, (y) => { const h = 0.01; return -(price(y + h, y, T, f) - price(y - h, y, T, f)) / (2 * h) / price(y, y, T, f) * 100; }));
    def('bondret', '채권수익률추정', C10, '금리 변화로 추정한 액면 채권의 칸 수익률 (%, 듀레이션·컨벡시티 근사 + 이자). 금리 자료, 만기 년', ['s:금리', 'n:만기년=10', 'n:연횟수=2'], 'series', (s, T, f) => { const d = shiftCalc(s, 1, (a, b) => a - b); return mk(s.t, s.v.map((y, i) => { const dy = d.v[i]; if (!ok(dy) || !ok(y)) return NaN; const y0 = y - dy, h = 0.01, p0 = price(y0, y0, T, f), D = -(price(y0 + h, y0, T, f) - price(y0 - h, y0, T, f)) / (2 * h) / p0 * 100, C = (price(y0 + h, y0, T, f) + price(y0 - h, y0, T, f) - 2 * p0) / (p0 * (h / 100) ** 2); return (-D * dy / 100 + 0.5 * C * (dy / 100) ** 2) * 100 + y0 / ppy(s); }), s); });
    def('spreadbp', '스프레드bp', C10, '두 금리의 차이를 bp로 ((자료1 − 자료2) × 100)', ['s:금리1', 's:금리2'], 'series', (a, b) => { const bv = alignTo(a, b); return mk(a.t, a.v.map((v, i) => (ok(v) && ok(bv[i]) ? (v - bv[i]) * 100 : NaN)), a); });
    def('fwd', '선도금리', C10, '두 만기의 금리에서 구한 선도금리 (%): 만기1부터 만기2까지의 기간 금리', ['s:금리1', 's:금리2', 'n:만기1', 'n:만기2'], 'series', (a, b, t1, t2) => { const bv = alignTo(a, b); return mk(a.t, a.v.map((v, i) => (ok(v) && ok(bv[i]) && t2 > t1 ? (((1 + bv[i] / 100) ** t2 / (1 + v / 100) ** t1) ** (1 / (t2 - t1)) - 1) * 100 : NaN)), a); });
    def('carry', '캐리롤다운', C10, '1년 보유 시 캐리(만기 금리 − 짧은 금리)와 롤다운(만기가 1년 짧은 금리와의 차 × 듀레이션)의 합 (%)', ['s:만기금리', 's:짧은금리', 's:한해짧은만기금리', 'n:만기년=10'], 'series', (a, b, c, T) => { const bv = alignTo(a, b), cv = alignTo(a, c); return mk(a.t, a.v.map((v, i) => { if (!ok(v) || !ok(bv[i]) || !ok(cv[i])) return NaN; const h = 0.01, D = -(price(v + h, v, T - 1, 2) - price(v - h, v, T - 1, 2)) / (2 * h) / price(v, v, T - 1, 2) * 100; return (v - bv[i]) + (v - cv[i]) * D; }), a); });
    def('breakeven', '손익분기인플레', C10, '명목 금리 − 실질 금리 (기대 인플레이션, %p)', ['s:명목금리', 's:실질금리'], 'series', (a, b) => { const bv = alignTo(a, b); return mk(a.t, a.v.map((v, i) => (ok(v) && ok(bv[i]) ? v - bv[i] : NaN)), a); });

    const api = { gammainc, chi2sf, fsf, normsf, hp, rets };
    if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.LabFormula2 = api;
})(typeof window !== 'undefined' ? window : globalThis);
