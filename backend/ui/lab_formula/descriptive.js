    def('quantile', '분위수', C1, '아래에서부터 q 비율 위치의 값 (0.5면 중앙값)', ['s:자료', 'n:q=0.5'], 'num', (s, q) => quantile(vals(s), q));
    def('iqr', '사분위범위', C1, '75% 값 − 25% 값', ['s:자료'], 'num', S((a) => quantile(a, 0.75) - quantile(a, 0.25)));
    def('skew', '왜도', C1, '분포가 한쪽으로 치우친 정도', ['s:자료'], 'num', S((a) => { const n = a.length, m = mean(a), s = sd(a); return n / ((n - 1) * (n - 2)) * sum(a.map((v) => ((v - m) / s) ** 3)); }));
    def('kurt', '첨도', C1, '꼬리가 두꺼운 정도 (정규분포가 0)', ['s:자료'], 'num', S((a) => { const n = a.length, m = mean(a), s = sd(a); return n * (n + 1) / ((n - 1) * (n - 2) * (n - 3)) * sum(a.map((v) => ((v - m) / s) ** 4)) - 3 * (n - 1) ** 2 / ((n - 2) * (n - 3)); }));
    def('sem', '표준오차', C1, '평균의 표준오차', ['s:자료'], 'num', S((a) => sd(a) / Math.sqrt(a.length)));
    def('first', '첫값', C1, '처음 값', ['s:자료'], 'num', S((a) => a[0]));
    def('last', '끝값', C1, '마지막 값', ['s:자료'], 'num', S((a) => a[a.length - 1]));

