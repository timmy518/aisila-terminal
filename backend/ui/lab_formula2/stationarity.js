    def('granger', '그레인저인과', C6, '둘째 자료의 과거가 첫째 자료를 예측하는 데 보탬이 되는가 (F검정). 자료는 정상 시계열(수익률·차분)이어야 한다', ['s:대상', 's:원인', 'n:시차=4'], 'table', (x, y, lags) => {
        const [a, b] = pairs(x, y), p = Math.max(1, Math.round(lags)), yy = [], Xr = [], Xu = [];
        for (let k = 0; k < p; k++) { Xr.push([]); Xu.push([]); } for (let k = 0; k < p; k++) Xu.push([]);
        for (let i = p; i < a.length; i++) { yy.push(a[i]); for (let k = 0; k < p; k++) { Xr[k].push(a[i - 1 - k]); Xu[k].push(a[i - 1 - k]); Xu[p + k].push(b[i - 1 - k]); } }
        const rr = ols(yy, Xr), ru = ols(yy, Xu), sse = (r) => sum(r.resid.map((v) => v * v)), n = yy.length, f = ((sse(rr) - sse(ru)) / p) / (sse(ru) / (n - 2 * p - 1)), pv = fsf(f, p, n - 2 * p - 1);
        return table(['항목', '값'], [['시차', p], ['관측 수', n], ['F값', f], ['유의확률', pv], ['판정', pv < 0.05 ? '원인 → 대상 예측에 보탬 (5%)' : '보탬이 없음을 기각 못 함']], '그레인저 인과 검정'); });
    def('mk', '추세검정', C6, '단조 추세가 있는가 (Mann-Kendall, 분포를 가정하지 않음)', ['s:자료'], 'table', (s) => {
        const a = vals(s), n = a.length; if (n > 5000) throw new Error('추세검정은 5,000칸까지만 계산합니다 (주기를 바꾸거나 구간을 좁히세요)');
        let S = 0; for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) S += Math.sign(a[j] - a[i]);
        const v = n * (n - 1) * (2 * n + 5) / 18, z = S > 0 ? (S - 1) / Math.sqrt(v) : S < 0 ? (S + 1) / Math.sqrt(v) : 0, p = 2 * normsf(Math.abs(z));
        return table(['항목', '값'], [['S', S], ['Z값', z], ['유의확률 (양측)', p], ['판정', p < 0.05 ? (S > 0 ? '상승 추세 (5%)' : '하락 추세 (5%)') : '추세 없음을 기각 못 함']], 'Mann-Kendall 추세 검정'); });
