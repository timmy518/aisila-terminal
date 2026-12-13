    const C1 = '기술통계';
    def('count', '개수', C1, '값이 있는 칸의 수', ['s:자료'], 'num', S((a) => a.length));
    def('sum', '합', C1, '모든 값의 합', ['s:자료'], 'num', S(sum));
    def('mean', '평균', C1, '산술평균', ['s:자료'], 'num', S(mean));
    def('gmean', '기하평균', C1, '기하평균 (값이 모두 0보다 커야 한다)', ['s:자료'], 'num', S((a) => Math.exp(mean(a.map(Math.log)))));
    def('hmean', '조화평균', C1, '조화평균', ['s:자료'], 'num', S((a) => a.length / sum(a.map((v) => 1 / v))));
    def('wmean', '가중평균', C1, '가중치 자료로 가중한 평균', ['s:자료', 's:가중치'], 'num', (x, w) => { const [a, b] = pairs(x, w); return sum(a.map((v, i) => v * b[i])) / sum(b); });
    def('tmean', '절사평균', C1, '양쪽 끝의 일정 비율을 빼고 낸 평균', ['s:자료', 'n:비율=0.1'], 'num', (s, p) => { const a = sorted(vals(s)), k = Math.floor(a.length * p); return mean(a.slice(k, a.length - k)); });
    def('median', '중앙값', C1, '가운데 값', ['s:자료'], 'num', S((a) => quantile(a, 0.5)));
    def('mode', '최빈값', C1, '가장 자주 나온 값', ['s:자료'], 'num', S((a) => { const c = new Map(); let best = NaN, top = 0; a.forEach((v) => { const n = (c.get(v) || 0) + 1; c.set(v, n); if (n > top) { top = n; best = v; } }); return best; }));
    def('min', '최소', C1, '가장 작은 값', ['s:자료'], 'num', S((a) => Math.min(...a)));
    def('max', '최대', C1, '가장 큰 값', ['s:자료'], 'num', S((a) => Math.max(...a)));
    def('range', '범위', C1, '최대 − 최소', ['s:자료'], 'num', S((a) => Math.max(...a) - Math.min(...a)));
    def('variance', '분산', C1, '표본분산 (모집단=1이면 모분산)', ['s:자료', 'n:모집단=0'], 'num', (s, pop) => variance(vals(s), !!pop));
    // 확장 공식을 불러오기 전에는 기존처럼 var로도 분산을 계산한다.
    // 확장 목록에서는 var가 VaR을 가리키며, variance와 분산은 두 목록에서 같다.
    BY_NAME.set('var', BY_NAME.get('variance'));
    def('std', '표준편차', C1, '표본 표준편차 (모집단=1이면 모표준편차)', ['s:자료', 'n:모집단=0'], 'num', (s, pop) => sd(vals(s), !!pop));
    def('cv', '변동계수', C1, '표준편차 ÷ 평균', ['s:자료'], 'num', S((a) => sd(a) / mean(a)));
    def('mad', '평균절대편차', C1, '평균에서 떨어진 거리의 평균', ['s:자료'], 'num', S((a) => { const m = mean(a); return mean(a.map((v) => Math.abs(v - m))); }));
    def('quantile', '분위수', C1, '아래에서부터 q 비율 위치의 값 (0.5면 중앙값)', ['s:자료', 'n:q=0.5'], 'num', (s, q) => quantile(vals(s), q));
    def('iqr', '사분위범위', C1, '75% 값 − 25% 값', ['s:자료'], 'num', S((a) => quantile(a, 0.75) - quantile(a, 0.25)));
    def('skew', '왜도', C1, '분포가 한쪽으로 치우친 정도', ['s:자료'], 'num', S((a) => { const n = a.length, m = mean(a), s = sd(a); return n / ((n - 1) * (n - 2)) * sum(a.map((v) => ((v - m) / s) ** 3)); }));
    def('kurt', '첨도', C1, '꼬리가 두꺼운 정도 (정규분포가 0)', ['s:자료'], 'num', S((a) => { const n = a.length, m = mean(a), s = sd(a); return n * (n + 1) / ((n - 1) * (n - 2) * (n - 3)) * sum(a.map((v) => ((v - m) / s) ** 4)) - 3 * (n - 1) ** 2 / ((n - 2) * (n - 3)); }));
    def('sem', '표준오차', C1, '평균의 표준오차', ['s:자료'], 'num', S((a) => sd(a) / Math.sqrt(a.length)));
    def('first', '첫값', C1, '처음 값', ['s:자료'], 'num', S((a) => a[0]));
    def('last', '끝값', C1, '마지막 값', ['s:자료'], 'num', S((a) => a[a.length - 1]));

