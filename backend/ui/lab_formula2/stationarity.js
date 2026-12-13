    def('mk', '추세검정', C6, '단조 추세가 있는가 (Mann-Kendall, 분포를 가정하지 않음)', ['s:자료'], 'table', (s) => {
        const a = vals(s), n = a.length; if (n > 5000) throw new Error('추세검정은 5,000칸까지만 계산합니다 (주기를 바꾸거나 구간을 좁히세요)');
        let S = 0; for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) S += Math.sign(a[j] - a[i]);
        const v = n * (n - 1) * (2 * n + 5) / 18, z = S > 0 ? (S - 1) / Math.sqrt(v) : S < 0 ? (S + 1) / Math.sqrt(v) : 0, p = 2 * normsf(Math.abs(z));
        return table(['항목', '값'], [['S', S], ['Z값', z], ['유의확률 (양측)', p], ['판정', p < 0.05 ? (S > 0 ? '상승 추세 (5%)' : '하락 추세 (5%)') : '추세 없음을 기각 못 함']], 'Mann-Kendall 추세 검정'); });
