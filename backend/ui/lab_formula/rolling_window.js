    def('rstd', '이동표준편차', C3, '최근 n개의 표준편차', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => sd(w)));
    def('rvar', '이동분산', C3, '최근 n개의 분산', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => variance(w)));
    def('rmin', '이동최소', C3, '최근 n개 중 최소', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => Math.min(...w)));
    def('rmax', '이동최대', C3, '최근 n개 중 최대', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => Math.max(...w)));
    def('rsum', '이동합', C3, '최근 n개의 합', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, sum));
    def('rquantile', '이동분위수', C3, '최근 n개에서의 분위수', ['s:자료', 'n:창=60', 'n:q=0.5'], 'series', (s, n, q) => roll(s, n, (w) => quantile(w, q)));
    def('rz', '이동z점수', C3, '최근 n개 기준으로 표준화한 값', ['s:자료', 'n:창=60'], 'series', (s, n) => roll(s, n, (w) => (w[w.length - 1] - mean(w)) / sd(w)));
