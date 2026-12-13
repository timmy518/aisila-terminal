    def('rstd', '이동표준편차', C3, '최근 n개의 표준편차', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => sd(w)));
    def('rvar', '이동분산', C3, '최근 n개의 분산', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => variance(w)));
    def('rmin', '이동최소', C3, '최근 n개 중 최소', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => Math.min(...w)));
    def('rmax', '이동최대', C3, '최근 n개 중 최대', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => Math.max(...w)));
    def('rsum', '이동합', C3, '최근 n개의 합', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, sum));
    def('rquantile', '이동분위수', C3, '최근 n개에서의 분위수', ['s:자료', 'n:창=60', 'n:q=0.5'], 'series', (s, n, q) => roll(s, n, (w) => quantile(w, q)));
    def('rz', '이동z점수', C3, '최근 n개 기준으로 표준화한 값', ['s:자료', 'n:창=60'], 'series', (s, n) => roll(s, n, (w) => (w[w.length - 1] - mean(w)) / sd(w)));
    def('rcorr', '이동상관', C3, '최근 n개로 계산한 두 자료의 상관계수', ['s:자료1', 's:자료2', 'n:창=60'], 'series', (a, b, n) => roll2(a, b, n, (x, y) => pearson(x, y)));
    def('rcov', '이동공분산', C3, '최근 n개로 계산한 공분산', ['s:자료1', 's:자료2', 'n:창=60'], 'series', (a, b, n) => roll2(a, b, n, covar));
    def('rbeta', '이동베타', C3, '최근 n개로 계산한 베타 (대상을 기준 자료로 회귀한 기울기)', ['s:대상', 's:기준', 'n:창=60'], 'series', (a, b, n) => roll2(a, b, n, (y, x) => covar(x, y) / variance(x)));
    def('rslope', '이동기울기', C3, '최근 n개에 직선을 맞춘 기울기 (한 칸당 변화)', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => slopeOf(w)));
    def('rr2', '이동결정계수', C3, '최근 n개에 맞춘 직선의 설명력', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => ols(w, [w.map((_, i) => i)]).r2));
    def('cummax', '누적최대', C3, '처음부터 지금까지의 최대', ['s:자료'], 'series', (s) => { let m = -Infinity; return map(s, (v) => (m = Math.max(m, v))); });
    def('cummin', '누적최소', C3, '처음부터 지금까지의 최소', ['s:자료'], 'series', (s) => { let m = Infinity; return map(s, (v) => (m = Math.min(m, v))); });
    def('cummean', '누적평균', C3, '처음부터 지금까지의 평균', ['s:자료'], 'series', (s) => { let t = 0, n = 0; return map(s, (v) => (t += v) / ++n); });
    def('drawdown', '낙폭', C3, '직전 최고점 대비 하락률 (%)', ['s:자료'], 'series', (s) => { let m = -Infinity; return map(s, (v) => { m = Math.max(m, v); return (v / m - 1) * 100; }); });

