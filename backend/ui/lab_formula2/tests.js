    def('ftest', '등분산검정', C6, '두 자료의 분산이 다른가 (F검정)', ['s:자료1', 's:자료2'], 'table', (x, y) => {
        const a = vals(x), b = vals(y), f = variance(a) / variance(b), p = 2 * Math.min(fsf(f, a.length - 1, b.length - 1), 1 - fsf(f, a.length - 1, b.length - 1));
        return table(['항목', '값'], [['분산1', variance(a)], ['분산2', variance(b)], ['F값', f], ['유의확률 (양측)', p], ['판정', verdict(p)]], '등분산 F검정'); });
    def('jb', '정규성검정', C6, '분포가 정규분포인가 (Jarque-Bera: 왜도·첨도로 본다)', ['s:자료'], 'table', (s) => {
        const a = vals(s), n = a.length, m = mean(a), d = sd(a, true), sk = mean(a.map((v) => ((v - m) / d) ** 3)), ku = mean(a.map((v) => ((v - m) / d) ** 4)) - 3, jb = n / 6 * (sk * sk + ku * ku / 4), p = Math.exp(-jb / 2);
        return table(['항목', '값'], [['관측 수', n], ['왜도', sk], ['초과첨도', ku], ['JB 통계량', jb], ['유의확률', p], ['판정', p < 0.05 ? '정규분포가 아니다' : '정규분포를 기각 못 함']], 'Jarque-Bera 정규성 검정'); });
