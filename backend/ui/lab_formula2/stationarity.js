    const acfs = (a, h) => Array.from({ length: h }, (_, k) => pearson(a.slice(k + 1), a.slice(0, a.length - k - 1)));
    def('ljungbox', '자기상관검정', C6, '시차 h까지 자기상관이 없는가 (Ljung-Box). 수익률이면 "예측 가능한 패턴이 없는가"', ['s:자료', 'n:시차=10'], 'table', (s, h) => {
        const a = vals(s), n = a.length, r = acfs(a, Math.round(h)), q = n * (n + 2) * sum(r.map((v, k) => v * v / (n - k - 1))), p = chi2sf(q, Math.round(h));
        return table(['항목', '값'], [['관측 수', n], ['시차', Math.round(h)], ['Q 통계량', q], ['유의확률', p], ['판정', p < 0.05 ? '자기상관 있음' : '자기상관 없음을 기각 못 함']], 'Ljung-Box 검정'); });
    function adf(a, lags, trend) {  // 증가분을 전 값과 지난 증가분들로 회귀. 돌려주는 것: {t, n, lags}
        lags = Math.max(0, Math.round(lags));
        const d = a.slice(1).map((v, i) => v - a[i]), y = [], X = [[]];
        for (let k = 0; k < lags; k++) X.push([]);
        if (trend) X.push([]);
        for (let i = lags; i < d.length; i++) { y.push(d[i]); X[0].push(a[i]); for (let k = 0; k < lags; k++) X[1 + k].push(d[i - 1 - k]); if (trend) X[X.length - 1].push(i); }
        const r = ols(y, X);
        return { t: r.t[1], n: y.length, lags };
    }
    const ADF_CRIT = { c: [-3.43, -2.86, -2.57], ct: [-3.96, -3.41, -3.13] };
    def('adf', '단위근검정', C6, '자료가 추세 없이 떠도는(단위근, 비정상) 시계열인가 (Augmented Dickey-Fuller). t값이 임계값보다 더 작으면 정상 시계열', ['s:자료', 'n:시차=4', 'n:추세=0'], 'table', (s, lags, trend) => {
        const r = adf(vals(s), lags, !!trend), c = ADF_CRIT[trend ? 'ct' : 'c'];
        return table(['항목', '값'], [['ADF t값', r.t], ['관측 수', r.n], ['시차', r.lags], ['임계값 1%', c[0]], ['임계값 5%', c[1]], ['임계값 10%', c[2]], ['판정', r.t < c[1] ? '5%에서 단위근 기각 (정상 시계열)' : r.t < c[2] ? '10%에서만 기각' : '단위근을 기각 못 함 (비정상)']], 'ADF 단위근 검정' + (trend ? ' (상수+추세)' : ' (상수)')); });
    def('coint', '공적분검정', C6, '두 자료가 장기에 같이 움직이는가 (Engle-Granger: 회귀 잔차의 단위근 검정)', ['s:자료1', 's:자료2', 'n:시차=4'], 'table', (x, y, lags) => {
        const [a, b] = pairs(x, y), r = ols(a, [b]), res = r.resid, u = adf(res, lags, false), c = [-3.90, -3.34, -3.04];
        return table(['항목', '값'], [['회귀 기울기', r.beta[1]], ['회귀 절편', r.beta[0]], ['잔차 ADF t값', u.t], ['관측 수', u.n], ['임계값 1%', c[0]], ['임계값 5%', c[1]], ['임계값 10%', c[2]], ['판정', u.t < c[1] ? '5%에서 공적분 있음' : u.t < c[2] ? '10%에서만 공적분' : '공적분 없음을 기각 못 함']], 'Engle-Granger 공적분 검정'); });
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
