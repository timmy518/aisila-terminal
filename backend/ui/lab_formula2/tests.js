
    // ---------------------------------------------------------------- 검정
    const C6 = '검정';
    def('ttest', 't검정', C6, '평균이 기준값과 다른가 (단일표본 t검정). 수익률 자료면 기준값 0으로 "평균이 0과 다른가"', ['s:자료', 'n:기준값=0'], 'table', (s, mu) => {
        const a = vals(s), n = a.length, t = (mean(a) - mu) / (sd(a) / Math.sqrt(n)), p = 2 * (1 - tcdf(Math.abs(t), n - 1));
        return table(['항목', '값'], [['평균', mean(a)], ['기준값', mu], ['표준오차', sd(a) / Math.sqrt(n)], ['t값', t], ['자유도', n - 1], ['유의확률 (양측)', p], ['판정', verdict(p)]], '단일표본 t검정'); });
    def('ttest2', '두표본t검정', C6, '두 자료의 평균이 다른가 (Welch t검정, 분산이 달라도 된다)', ['s:자료1', 's:자료2'], 'table', (x, y) => {
        const a = vals(x), b = vals(y), n1 = a.length, n2 = b.length, v1 = variance(a) / n1, v2 = variance(b) / n2, t = (mean(a) - mean(b)) / Math.sqrt(v1 + v2);
        const df = (v1 + v2) ** 2 / (v1 * v1 / (n1 - 1) + v2 * v2 / (n2 - 1)), p = 2 * (1 - tcdf(Math.abs(t), df));
        return table(['항목', '값'], [['평균1', mean(a)], ['평균2', mean(b)], ['차이', mean(a) - mean(b)], ['t값', t], ['자유도 (Welch)', df], ['유의확률 (양측)', p], ['판정', verdict(p)]], '두표본 t검정'); });
    def('ttestp', '대응t검정', C6, '같은 날짜끼리 짝지은 두 자료의 차이 평균이 0인가', ['s:자료1', 's:자료2'], 'table', (x, y) => {
        const [a, b] = pairs(x, y), d = a.map((v, i) => v - b[i]), n = d.length, t = mean(d) / (sd(d) / Math.sqrt(n)), p = 2 * (1 - tcdf(Math.abs(t), n - 1));
        return table(['항목', '값'], [['쌍의 수', n], ['차이 평균', mean(d)], ['t값', t], ['유의확률 (양측)', p], ['판정', verdict(p)]], '대응표본 t검정'); });
    def('ftest', '등분산검정', C6, '두 자료의 분산이 다른가 (F검정)', ['s:자료1', 's:자료2'], 'table', (x, y) => {
        const a = vals(x), b = vals(y), f = variance(a) / variance(b), p = 2 * Math.min(fsf(f, a.length - 1, b.length - 1), 1 - fsf(f, a.length - 1, b.length - 1));
        return table(['항목', '값'], [['분산1', variance(a)], ['분산2', variance(b)], ['F값', f], ['유의확률 (양측)', p], ['판정', verdict(p)]], '등분산 F검정'); });
    def('jb', '정규성검정', C6, '분포가 정규분포인가 (Jarque-Bera: 왜도·첨도로 본다)', ['s:자료'], 'table', (s) => {
        const a = vals(s), n = a.length, m = mean(a), d = sd(a, true), sk = mean(a.map((v) => ((v - m) / d) ** 3)), ku = mean(a.map((v) => ((v - m) / d) ** 4)) - 3, jb = n / 6 * (sk * sk + ku * ku / 4), p = Math.exp(-jb / 2);
        return table(['항목', '값'], [['관측 수', n], ['왜도', sk], ['초과첨도', ku], ['JB 통계량', jb], ['유의확률', p], ['판정', p < 0.05 ? '정규분포가 아니다' : '정규분포를 기각 못 함']], 'Jarque-Bera 정규성 검정'); });
