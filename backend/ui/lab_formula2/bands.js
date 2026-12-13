    def('bbu', '볼린저상단', C9, '이동평균 + k × 이동표준편차', ['s:가격', 'n:창=20', 'n:k=2'], 'series', (s, n, k) => roll(s, n, (w) => mean(w) + k * sd(w)));
    def('bbl', '볼린저하단', C9, '이동평균 − k × 이동표준편차', ['s:가격', 'n:창=20', 'n:k=2'], 'series', (s, n, k) => roll(s, n, (w) => mean(w) - k * sd(w)));
    def('bbw', '볼린저폭', C9, '(상단 − 하단) ÷ 이동평균 (%)', ['s:가격', 'n:창=20', 'n:k=2'], 'series', (s, n, k) => roll(s, n, (w) => 2 * k * sd(w) / mean(w) * 100));
    def('bbp', '볼린저위치', C9, '밴드 안의 위치 (0 하단, 1 상단)', ['s:가격', 'n:창=20', 'n:k=2'], 'series', (s, n, k) => roll(s, n, (w) => { const m = mean(w), d = sd(w); return (w[w.length - 1] - (m - k * d)) / (2 * k * d); }));
