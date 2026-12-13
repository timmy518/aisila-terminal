    const F = typeof module !== 'undefined' && module.exports ? require('./lab_formula.js') : root.LabFormula;
    const { def, isSeries, alignTo, freqOf, PER_YEAR, indexAt } = F;
    const { mean, sd, variance, quantile, pearson, ols, tcdf, betainc, lgamma, sum, covar } = F.stats;
    const { ok, mk, map, roll, roll2, shiftCalc, pairs, vals, table, sorted } = F.tools;
    const S = (f) => (s) => f(vals(s));
    const ppy = (s) => PER_YEAR[freqOf(s)] || 252;  // 한 해의 칸 수 (일 252, 주 52, 월 12 …)
    // 가격 자료 → 단순 수익률(소수). 빈값은 건너뛴다
    const rets = (s) => { const t = [], v = []; let prev = NaN; s.v.forEach((x, i) => { if (!ok(x)) return; if (ok(prev) && prev !== 0) { t.push(s.t[i]); v.push(x / prev - 1); } prev = x; }); return mk(t, v, s); };
    const retPairs = (a, b) => pairs(rets(a), rets(b));
