    def('granger', '그레인저인과', C6, '둘째 자료의 과거가 첫째 자료를 예측하는 데 보탬이 되는가 (F검정). 자료는 정상 시계열(수익률·차분)이어야 한다', ['s:대상', 's:원인', 'n:시차=4'], 'table', (x, y, lags) => {
        const [a, b] = pairs(x, y), p = Math.max(1, Math.round(lags)), yy = [], Xr = [], Xu = [];
        for (let k = 0; k < p; k++) { Xr.push([]); Xu.push([]); } for (let k = 0; k < p; k++) Xu.push([]);
        for (let i = p; i < a.length; i++) { yy.push(a[i]); for (let k = 0; k < p; k++) { Xr[k].push(a[i - 1 - k]); Xu[k].push(a[i - 1 - k]); Xu[p + k].push(b[i - 1 - k]); } }
        const rr = ols(yy, Xr), ru = ols(yy, Xu), sse = (r) => sum(r.resid.map((v) => v * v)), n = yy.length, f = ((sse(rr) - sse(ru)) / p) / (sse(ru) / (n - 2 * p - 1)), pv = fsf(f, p, n - 2 * p - 1);
        return table(['항목', '값'], [['시차', p], ['관측 수', n], ['F값', f], ['유의확률', pv], ['판정', pv < 0.05 ? '원인 → 대상 예측에 보탬 (5%)' : '보탬이 없음을 기각 못 함']], '그레인저 인과 검정'); });
