    const acfs = (a, h) => Array.from({ length: h }, (_, k) => pearson(a.slice(k + 1), a.slice(0, a.length - k - 1)));
    def('ljungbox', '자기상관검정', C6, '시차 h까지 자기상관이 없는가 (Ljung-Box). 수익률이면 "예측 가능한 패턴이 없는가"', ['s:자료', 'n:시차=10'], 'table', (s, h) => {
        const a = vals(s), n = a.length, r = acfs(a, Math.round(h)), q = n * (n + 2) * sum(r.map((v, k) => v * v / (n - k - 1))), p = chi2sf(q, Math.round(h));
        return table(['항목', '값'], [['관측 수', n], ['시차', Math.round(h)], ['Q 통계량', q], ['유의확률', p], ['판정', p < 0.05 ? '자기상관 있음' : '자기상관 없음을 기각 못 함']], 'Ljung-Box 검정'); });
