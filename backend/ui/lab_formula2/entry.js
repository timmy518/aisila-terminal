// 랩 탭 공식 2단계 (2026-10-11): 검정 · 시계열 · 성과·위험 · 기술지표 · 채권. lab_formula.js의 def()로 공식을 더하므로 화면의 공식 목록에 저절로 나온다.
// 화면 없이도 돌아간다: node에서 require('./lab_formula2.js')로 시험할 수 있다.
(function (root) {
    'use strict';
/* @include lab_formula2/returns.js */
/* @include lab_formula2/distributions.js */
/* @include lab_formula2/mean_tests.js */
/* @include lab_formula2/tests.js */
/* @include lab_formula2/autocorrelation.js */
/* @include lab_formula2/unit_root.js */
/* @include lab_formula2/predictability.js */
/* @include lab_formula2/stationarity.js */
/* @include lab_formula2/hp.js */
/* @include lab_formula2/filters.js */
/* @include lab_formula2/autoregression.js */
/* @include lab_formula2/seasonal.js */
/* @include lab_formula2/forecast.js */
/* @include lab_formula2/annual.js */
/* @include lab_formula2/ratios.js */
/* @include lab_formula2/tail.js */
/* @include lab_formula2/benchmark.js */
/* @include lab_formula2/performance.js */
/* @include lab_formula2/wilder.js */
/* @include lab_formula2/macd.js */
/* @include lab_formula2/bands.js */
/* @include lab_formula2/oscillators.js */
/* @include lab_formula2/momentum.js */
/* @include lab_formula2/technical.js */
/* @include lab_formula2/bond_price.js */
/* @include lab_formula2/bond_risk.js */
/* @include lab_formula2/bonds.js */
    const api = { gammainc, chi2sf, fsf, normsf, hp, rets };
    if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.LabFormula2 = api;
})(typeof window !== 'undefined' ? window : globalThis);
