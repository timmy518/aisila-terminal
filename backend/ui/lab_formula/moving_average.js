    const C3 = '이동·누적 계산';
    def('sma', '이동평균', C3, '최근 n개의 평균', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, mean));
    def('ema', '지수이동평균', C3, '최근 값에 더 큰 비중을 둔 평균', ['s:자료', 'n:창=20'], 'series', (s, n) => { const k = 2 / (n + 1); let e = NaN; return map(s, (v) => (e = ok(e) ? v * k + e * (1 - k) : v)); });
    def('wma', '가중이동평균', C3, '최근일수록 비중이 선형으로 커지는 평균', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => sum(w.map((v, i) => v * (i + 1))) / (w.length * (w.length + 1) / 2)));
    def('rmedian', '이동중앙값', C3, '최근 n개의 중앙값', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => quantile(w, 0.5)));
