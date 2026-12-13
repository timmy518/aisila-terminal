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
