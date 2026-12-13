    const C5 = '회귀·추세';
    const regress = (y, xs) => { const cols = [y.v].concat(xs.map((x) => alignTo(y, x))), keep = y.v.map((_, i) => i).filter((i) => cols.every((c) => ok(c[i]))); return { r: ols(keep.map((i) => cols[0][i]), cols.slice(1).map((c) => keep.map((i) => c[i]))), keep }; };
    def('slope', '기울기', C5, '자료 하나면 한 칸당 변화(시간에 대한 직선 기울기), 둘이면 첫째를 둘째로 회귀한 기울기', ['s:자료', 's:설명변수?'], 'num', (y, x) => (x ? regress(y, [x]).r.beta[1] : slopeOf(vals(y))));
    def('intercept', '절편', C5, '회귀 직선의 절편', ['s:자료', 's:설명변수?'], 'num', (y, x) => (x ? regress(y, [x]).r.beta[0] : ols(vals(y), [vals(y).map((_, i) => i)]).beta[0]));
    def('r2', '결정계수', C5, '직선이 설명하는 비율 (0~1)', ['s:자료', 's:설명변수?'], 'num', (y, x) => (x ? regress(y, [x]).r.r2 : ols(vals(y), [vals(y).map((_, i) => i)]).r2));
    def('linreg', '선형회귀', C5, '첫 자료를 나머지 자료들로 회귀한 결과 표 (계수, 표준오차, t값, 유의확률)', ['s:대상', 's*:설명변수들'], 'table', (y, ...xs) => {
        const { r } = regress(y, xs), names = ['절편'].concat(xs.map((x, i) => x.name || `설명변수${i + 1}`));
        return table(['항', '계수', '표준오차', 't값', '유의확률'], names.map((n, i) => [n, r.beta[i], r.se[i], r.t[i], r.p[i]]).concat([['결정계수', r.r2, '', '', ''], ['관측 수', r.n, '', '', '']]), '선형회귀'); });
    def('trend', '추세선', C5, '시간에 대해 맞춘 직선', ['s:자료'], 'series', (s) => { const idx = s.v.map((_, i) => i).filter((i) => ok(s.v[i])), r = ols(idx.map((i) => s.v[i]), [idx.map((_, k) => k)]), out = s.v.map(() => NaN); idx.forEach((i, k) => { out[i] = r.fit[k]; }); return mk(s.t, out, s); });
