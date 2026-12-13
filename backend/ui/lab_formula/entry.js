// 랩 탭의 공식 엔진: 식을 읽어서(parse) 자료에 적용한다(evaluate). 화면 없이도 돌아가므로 node로 시험할 수 있다.
//
// 값의 종류는 셋이다.
//   숫자          : 3.14
//   자료(시계열)   : { t: [날짜 수...], v: [값...], o, h, l(봉 자료일 때) }  — t는 1970-01-01부터의 날짜 수, 오름차순. 빈값은 NaN
//   표            : { table: true, cols: [...], rows: [[...], ...] }
// 자료 둘을 함께 계산할 때는 왼쪽 자료의 날짜를 기준으로 하고, 오른쪽은 그 날짜 이전의 가장 가까운 값을 쓴다 (일별 × 월별도 그대로 계산된다).
// 공식을 추가하려면 맨 아래 def(...) 한 줄을 더하면 되고, 화면의 공식 목록에도 저절로 나온다.
(function (root) {
    'use strict';
/* @include lab_formula/tokenize.js */
/* @include lab_formula/parser.js */
/* @include lab_formula/series.js */
/* @include lab_formula/alignment.js */
/* @include lab_formula/statistics.js */
/* @include lab_formula/ranks.js */
/* @include lab_formula/regression.js */
/* @include lab_formula/distributions.js */
/* @include lab_formula/windows.js */
/* @include lab_formula/resampling.js */
/* @include lab_formula/registry.js */
/* @include lab_formula/center.js */
/* @include lab_formula/dispersion.js */
/* @include lab_formula/distribution_shape.js */
/* @include lab_formula/descriptive.js */
/* @include lab_formula/changes.js */
/* @include lab_formula/reference.js */
/* @include lab_formula/normalization.js */
/* @include lab_formula/arithmetic.js */
/* @include lab_formula/editing.js */
/* @include lab_formula/frequency.js */
/* @include lab_formula/transforms.js */
/* @include lab_formula/moving_average.js */
/* @include lab_formula/rolling_window.js */
/* @include lab_formula/rolling_regression.js */
/* @include lab_formula/rolling.js */
/* @include lab_formula/association.js */
/* @include lab_formula/lags.js */
/* @include lab_formula/correlation.js */
/* @include lab_formula/linear.js */
/* @include lab_formula/polynomial.js */
/* @include lab_formula/local_trend.js */
/* @include lab_formula/trend.js */
/* @include lab_formula/operators.js */
/* @include lab_formula/evaluator.js */

    // def와 안쪽 도구들도 내보낸다: lab_formula2.js(검정·시계열·성과·기술지표·채권 공식, 2026-10-11)가 여기에 공식을 더한다
    const api = { parse, parseDefinition, evaluate, run, FUNCS, BY_NAME, def, isSeries, isTable, alignTo, toDay, dayText, freqOf, PER_YEAR, indexAt,
        stats: { mean, sd, variance, quantile, pearson, ols, tcdf, slopeOf, polyX, ranks, sum, covar, betainc, lgamma, corrP },
        tools: { ok, mk, map, roll, roll2, shiftCalc, pairs, vals, table, resample, agoChange, sorted, zs } };
    if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.LabFormula = api;
})(typeof window !== 'undefined' ? window : globalThis);
