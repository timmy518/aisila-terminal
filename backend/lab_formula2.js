// 랩 탭 공식 2단계 (2026-10-11): 검정 · 시계열 · 성과·위험 · 기술지표 · 채권. lab_formula.js의 def()로 공식을 더하므로 화면의 공식 목록에 저절로 나온다.
// 화면 없이도 돌아간다: node에서 require('./lab_formula2.js')로 시험할 수 있다.
(function (root) {
    'use strict';
    const F = typeof module !== 'undefined' && module.exports ? require('./lab_formula.js') : root.LabFormula;
    const { def, isSeries, alignTo, freqOf, PER_YEAR, indexAt } = F;
    const { mean, sd, variance, quantile, pearson, ols, tcdf, betainc, lgamma, sum, covar } = F.stats;
    const { ok, mk, map, roll, roll2, shiftCalc, pairs, vals, table, sorted } = F.tools;
    const S = (f) => (s) => f(vals(s));
    const ppy = (s) => PER_YEAR[freqOf(s)] || 252;  // 한 해의 칸 수 (일 252, 주 52, 월 12 …)
    // 가격 자료 → 단순 수익률(소수). 빈값은 건너뛴다
    const rets = (s) => { const t = [], v = []; let prev = NaN; s.v.forEach((x, i) => { if (!ok(x)) return; if (ok(prev) && prev !== 0) { t.push(s.t[i]); v.push(x / prev - 1); } prev = x; }); return mk(t, v, s); };
    const retPairs = (a, b) => pairs(rets(a), rets(b));

    // ---------------------------------------------------------------- 분포 함수
    function gammainc(a, x) {  // 정규화 하부 불완전 감마 P(a, x)
        if (x <= 0) return 0;
        if (x < a + 1) { let ap = a, s = 1 / a, d = s; for (let n = 1; n < 500; n++) { ap += 1; d *= x / ap; s += d; if (Math.abs(d) < Math.abs(s) * 1e-14) break; } return s * Math.exp(-x + a * Math.log(x) - lgamma(a)); }
        let b = x + 1 - a, c = 1 / 1e-300, d = 1 / b, h = d;
        for (let i = 1; i < 500; i++) { const an = -i * (i - a); b += 2; d = an * d + b; if (Math.abs(d) < 1e-300) d = 1e-300; c = b + an / c; if (Math.abs(c) < 1e-300) c = 1e-300; d = 1 / d; const del = d * c; h *= del; if (Math.abs(del - 1) < 1e-14) break; }
        return 1 - Math.exp(-x + a * Math.log(x) - lgamma(a)) * h;
    }
    const chi2sf = (q, k) => 1 - gammainc(k / 2, q / 2);  // 카이제곱 분포의 윗꼬리 확률
    const fsf = (f, d1, d2) => (f > 0 ? betainc(d2 / (d2 + d1 * f), d2 / 2, d1 / 2) : 1);  // F 분포의 윗꼬리 확률
    const normsf = (z) => 0.5 * erfc(z / Math.SQRT2);
    function erfc(x) { const z = Math.abs(x), t = 1 / (1 + z / 2), r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277))))))))); return x >= 0 ? r : 2 - r; }
    const verdict = (p) => (p < 0.01 ? '1%에서 유의' : p < 0.05 ? '5%에서 유의' : p < 0.1 ? '10%에서 유의' : '유의하지 않음');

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

    // ---------------------------------------------------------------- 시계열
    const C7 = '시계열';
    function hp(y, lam) {  // HP 필터: (I + λ K'K) τ = y 를 띠 행렬(폭 2) 대칭 양정치 풀이로 푼다
        const n = y.length; if (n < 5) return y.slice();
        const d0 = new Array(n).fill(0), d1 = new Array(n).fill(0), d2 = new Array(n).fill(0);
        for (let i = 0; i < n - 2; i++) { d0[i] += lam; d0[i + 1] += 4 * lam; d0[i + 2] += lam; d1[i] += -2 * lam; d1[i + 1] += -2 * lam; d2[i] += lam; }
        for (let i = 0; i < n; i++) d0[i] += 1;
        // 띠 콜레스키 (L D L')
        const L1 = new Array(n).fill(0), L2 = new Array(n).fill(0), D = new Array(n).fill(0);
        for (let i = 0; i < n; i++) {
            const a2 = i >= 2 ? d2[i - 2] : 0, a1 = i >= 1 ? d1[i - 1] : 0;
            const l2 = i >= 2 ? a2 / D[i - 2] : 0, l1 = i >= 1 ? (a1 - (i >= 2 ? L1[i - 1] * D[i - 2] * l2 : 0)) / D[i - 1] : 0;
            L2[i] = l2; L1[i] = l1;
            D[i] = d0[i] - (i >= 1 ? l1 * l1 * D[i - 1] : 0) - (i >= 2 ? l2 * l2 * D[i - 2] : 0);
        }
        const z = new Array(n).fill(0); for (let i = 0; i < n; i++) z[i] = y[i] - (i >= 1 ? L1[i] * z[i - 1] : 0) - (i >= 2 ? L2[i] * z[i - 2] : 0);
        const x = new Array(n).fill(0); for (let i = n - 1; i >= 0; i--) x[i] = z[i] / D[i] - (i + 1 < n ? L1[i + 1] * x[i + 1] : 0) - (i + 2 < n ? L2[i + 2] * x[i + 2] : 0);
        return x;
    }
    const onVals = (s, f) => { const idx = s.v.map((v, i) => i).filter((i) => ok(s.v[i])), out = f(idx.map((i) => s.v[i])), v = s.v.map(() => NaN); idx.forEach((i, k) => { v[i] = out[k]; }); return mk(s.t, v, s); };
    def('hp', 'HP추세', C7, 'Hodrick-Prescott 필터의 추세 성분. λ를 비우면 주기에 맞게(월 14400, 분기 1600, 연 100, 일 100000)', ['s:자료', 'n:람다?'], 'series', (s, lam) => onVals(s, (a) => hp(a, lam || { D: 100000, W: 100000, M: 14400, Q: 1600, A: 100 }[freqOf(s)])));
    def('hpcycle', 'HP순환', C7, 'HP 필터의 순환 성분 (자료 − 추세)', ['s:자료', 'n:람다?'], 'series', (s, lam) => { const t = onVals(s, (a) => hp(a, lam || { D: 100000, W: 100000, M: 14400, Q: 1600, A: 100 }[freqOf(s)])); return mk(s.t, s.v.map((v, i) => (ok(v) && ok(t.v[i]) ? v - t.v[i] : NaN)), s); });
    def('ses', '단순지수평활', C7, '지수평활 (α가 클수록 최근 값을 더 따른다)', ['s:자료', 'n:알파=0.3'], 'series', (s, a) => { let e = NaN; return map(s, (v) => (e = ok(e) ? a * v + (1 - a) * e : v)); });
    def('holt', '홀트평활', C7, '수준과 추세를 함께 평활 (Holt). 결과는 평활된 수준', ['s:자료', 'n:알파=0.3', 'n:베타=0.1'], 'series', (s, a, b) => { let L = NaN, T = 0; return map(s, (v) => { if (!ok(L)) { L = v; return v; } const prev = L; L = a * v + (1 - a) * (L + T); T = b * (L - prev) + (1 - b) * T; return L; }); });
    def('holtfc', '홀트예측', C7, 'Holt 평활을 연장한 h칸 뒤까지의 예측 표', ['s:자료', 'n:칸=12', 'n:알파=0.3', 'n:베타=0.1'], 'table', (s, h, a, b) => { let L = NaN, T = 0; vals(s).forEach((v) => { if (!ok(L)) { L = v; return; } const prev = L; L = a * v + (1 - a) * (L + T); T = b * (L - prev) + (1 - b) * T; }); return table(['칸 뒤', '예측'], Array.from({ length: Math.round(h) }, (_, i) => [i + 1, L + T * (i + 1)]), 'Holt 예측 (수준 + 추세 × 칸)'); });
    const lagMatrix = (a, p) => { const y = [], X = []; for (let k = 0; k < p; k++) X.push([]); for (let i = p; i < a.length; i++) { y.push(a[i]); for (let k = 0; k < p; k++) X[k].push(a[i - 1 - k]); } return { y, X }; };
    def('ar', '자기회귀', C7, 'AR(p) 모형을 맞춘 계수 표 (상수, 1칸 전 … p칸 전)', ['s:자료', 'n:차수=1'], 'table', (s, p) => { p = Math.max(1, Math.round(p)); const { y, X } = lagMatrix(vals(s), p), r = ols(y, X); return table(['항', '계수', '표준오차', 't값', '유의확률'], r.beta.map((b, i) => [i === 0 ? '상수' : `${i}칸 전`, b, r.se[i], r.t[i], r.p[i]]).concat([['결정계수', r.r2, '', '', ''], ['관측 수', r.n, '', '', '']]), `AR(${p})`); });
    def('arfit', '자기회귀적합', C7, 'AR(p) 모형이 설명하는 값 (한 칸 앞 예측치)', ['s:자료', 'n:차수=1'], 'series', (s, p) => { p = Math.max(1, Math.round(p)); return onVals(s, (a) => { const { y, X } = lagMatrix(a, p), r = ols(y, X); return a.map(() => NaN).map((_, i) => (i >= p ? r.fit[i - p] : NaN)); }); });
    def('arfc', '자기회귀예측', C7, 'AR(p) 모형을 연장한 h칸 뒤까지의 예측 표', ['s:자료', 'n:차수=1', 'n:칸=12'], 'table', (s, p, h) => { p = Math.max(1, Math.round(p)); const a = vals(s), { y, X } = lagMatrix(a, p), r = ols(y, X), hist = a.slice(), rows = []; for (let i = 0; i < Math.round(h); i++) { let v = r.beta[0]; for (let k = 0; k < p; k++) v += r.beta[1 + k] * hist[hist.length - 1 - k]; hist.push(v); rows.push([i + 1, v]); } return table(['칸 뒤', '예측'], rows, `AR(${p}) 예측`); });
    def('seasonal', '계절조정', C7, '이동평균 대비 비율로 구한 계절 요인을 나눈 값 (주기 12=월, 4=분기)', ['s:자료', 'n:주기=12'], 'series', (s, per) => onVals(s, (a) => { per = Math.max(2, Math.round(per)); const n = a.length, ma = a.map((_, i) => { if (i < Math.floor(per / 2) || i + Math.ceil(per / 2) > n - (per % 2 ? 0 : 1)) return NaN; const w = per % 2 ? a.slice(i - (per - 1) / 2, i + (per - 1) / 2 + 1) : a.slice(i - per / 2, i + per / 2 + 1).map((v, k, arr) => (k === 0 || k === arr.length - 1 ? v / 2 : v)); return sum(w) / per; });
        const fac = new Array(per).fill(0), cnt = new Array(per).fill(0); a.forEach((v, i) => { if (ok(ma[i]) && ma[i] !== 0) { fac[i % per] += v / ma[i]; cnt[i % per]++; } });
        const f = fac.map((t, k) => (cnt[k] ? t / cnt[k] : 1)), norm = mean(f); return a.map((v, i) => v / (f[i % per] / norm)); }));
    def('seasonfactor', '계절요인', C7, '주기별 계절 요인 표 (1이 평균, 1.1이면 그 자리가 평균보다 10% 높다)', ['s:자료', 'n:주기=12'], 'table', (s, per) => { const a = vals(s); per = Math.max(2, Math.round(per)); const n = a.length, ma = a.map((_, i) => (i < Math.floor(per / 2) || i + Math.ceil(per / 2) > n - 1 ? NaN : mean(a.slice(i - Math.floor(per / 2), i - Math.floor(per / 2) + per)))); const fac = new Array(per).fill(0), cnt = new Array(per).fill(0); a.forEach((v, i) => { if (ok(ma[i]) && ma[i] !== 0) { fac[i % per] += v / ma[i]; cnt[i % per]++; } }); const f = fac.map((t, k) => (cnt[k] ? t / cnt[k] : 1)), norm = mean(f); return table(['자리', '계절 요인'], f.map((v, k) => [k + 1, v / norm]), '계절 요인 (처음 칸부터 세어서)'); });
    def('ewmavol', 'EWMA변동성', C7, '지수가중 변동성 (RiskMetrics, λ=0.94). 가격 자료를 넣으면 수익률로 계산하고 연율 %', ['s:가격', 'n:람다=0.94'], 'series', (s, lam) => { const r = rets(s); let v = NaN; return mk(r.t, r.v.map((x) => { v = ok(v) ? lam * v + (1 - lam) * x * x : x * x; return Math.sqrt(v * ppy(s)) * 100; }), s); });
    def('garch', 'GARCH변동성', C7, 'GARCH(1,1) 조건부 변동성 (연율 %). 가격 자료를 넣는다. 계수는 가능도가 가장 큰 격자점으로 고른다', ['s:가격'], 'series', (s) => {
        const r = rets(s), x = r.v.map((v) => v - mean(r.v)), uv = variance(x, true); let best = null;
        for (let a = 0.02; a <= 0.3; a += 0.02) for (let b = 0.5; b <= 0.98; b += 0.02) { if (a + b >= 0.999) continue; const w = uv * (1 - a - b); let h = uv, ll = 0; for (let i = 0; i < x.length; i++) { ll += -0.5 * (Math.log(h) + x[i] * x[i] / h); h = w + a * x[i] * x[i] + b * h; } if (!best || ll > best.ll) best = { a, b, w, ll }; }
        let h = uv; const out = x.map((v) => { const cur = h; h = best.w + best.a * v * v + best.b * h; return Math.sqrt(cur * ppy(s)) * 100; }); const o = mk(r.t, out, s); o.name = `GARCH(1,1) α=${best.a.toFixed(2)} β=${best.b.toFixed(2)}`; return o; });
    def('rvol', '실현변동성', C7, '최근 n칸 수익률의 표준편차를 연율 %로 (가격 자료)', ['s:가격', 'n:창=20'], 'series', (s, n) => { const r = rets(s), o = roll(r, n, (w) => sd(w) * Math.sqrt(ppy(s)) * 100); return mk(o.t, o.v, s); });

    // ---------------------------------------------------------------- 성과·위험 (가격 자료를 넣는다)
    const C8 = '성과·위험';
    const years = (s) => { const t = s.t.filter((_, i) => ok(s.v[i])); return t.length > 1 ? (t[t.length - 1] - t[0]) / 365.25 : NaN; };
    const cagr = (s) => { const a = vals(s); return a.length > 1 && a[0] > 0 ? (a[a.length - 1] / a[0]) ** (1 / years(s)) - 1 : NaN; };
    def('cagr', '연복리수익률', C8, '처음부터 끝까지의 연 복리 수익률 (%)', ['s:가격'], 'num', (s) => cagr(s) * 100);
    def('totret', '누적수익률', C8, '처음 대비 끝의 수익률 (%)', ['s:가격'], 'num', (s) => { const a = vals(s); return (a[a.length - 1] / a[0] - 1) * 100; });
    def('annret', '연평균수익률', C8, '칸 수익률 평균 × 한 해의 칸 수 (산술, %)', ['s:가격'], 'num', (s) => mean(rets(s).v) * ppy(s) * 100);
    def('annvol', '연변동성', C8, '칸 수익률 표준편차 × √(한 해의 칸 수) (%)', ['s:가격'], 'num', (s) => sd(rets(s).v) * Math.sqrt(ppy(s)) * 100);
    def('sharpe', '샤프비율', C8, '(연평균수익률 − 무위험이자율) ÷ 연변동성', ['s:가격', 'n:무위험이자율%=0'], 'num', (s, rf) => { const r = rets(s).v; return (mean(r) * ppy(s) - rf / 100) / (sd(r) * Math.sqrt(ppy(s))); });
    def('sortino', '소르티노비율', C8, '(연평균수익률 − 무위험이자율) ÷ 하락 변동성', ['s:가격', 'n:무위험이자율%=0'], 'num', (s, rf) => { const r = rets(s).v, dn = Math.sqrt(mean(r.map((v) => Math.min(0, v) ** 2))) * Math.sqrt(ppy(s)); return (mean(r) * ppy(s) - rf / 100) / dn; });
    def('maxdd', '최대낙폭', C8, '최고점 대비 가장 크게 떨어진 폭 (%)', ['s:가격'], 'num', (s) => { let m = -Infinity, dd = 0; vals(s).forEach((v) => { m = Math.max(m, v); dd = Math.min(dd, v / m - 1); }); return dd * 100; });
    def('calmar', '칼마비율', C8, '연복리수익률 ÷ |최대낙폭|', ['s:가격'], 'num', (s) => { let m = -Infinity, dd = 0; vals(s).forEach((v) => { m = Math.max(m, v); dd = Math.min(dd, v / m - 1); }); return cagr(s) / Math.abs(dd); });
    def('winrate', '승률', C8, '오른 칸의 비율 (%)', ['s:가격'], 'num', (s) => { const r = rets(s).v; return r.filter((v) => v > 0).length / r.length * 100; });
    def('var', 'VaR', C8, '지난 수익률 분포에서 (1−q)% 확률로 넘지 않는 손실 (%, 양수가 손실). q=0.05면 95% VaR', ['s:가격', 'n:q=0.05'], 'num', (s, q) => -quantile(rets(s).v, q) * 100);
    def('cvar', 'CVaR', C8, 'VaR를 넘는 손실의 평균 (%, 기대손실)', ['s:가격', 'n:q=0.05'], 'num', (s, q) => { const r = rets(s).v, cut = quantile(r, q); return -mean(r.filter((v) => v <= cut)) * 100; });
    def('beta', '베타', C8, '기준 자료(시장) 수익률에 대한 민감도', ['s:가격', 's:기준가격'], 'num', (s, m) => { const [a, b] = retPairs(s, m); return covar(a, b) / variance(b); });
    def('alpha', '알파', C8, '베타로 설명되지 않는 연 초과수익률 (%, 젠센 알파)', ['s:가격', 's:기준가격', 'n:무위험이자율%=0'], 'num', (s, m, rf) => { const [a, b] = retPairs(s, m), beta = covar(a, b) / variance(b), r = rf / 100 / ppy(s); return (mean(a) - r - beta * (mean(b) - r)) * ppy(s) * 100; });
    def('te', '추적오차', C8, '기준 대비 초과수익률의 연 표준편차 (%)', ['s:가격', 's:기준가격'], 'num', (s, m) => { const [a, b] = retPairs(s, m); return sd(a.map((v, i) => v - b[i])) * Math.sqrt(ppy(s)) * 100; });
    def('ir', '정보비율', C8, '연 초과수익률 ÷ 추적오차', ['s:가격', 's:기준가격'], 'num', (s, m) => { const [a, b] = retPairs(s, m), d = a.map((v, i) => v - b[i]); return mean(d) * ppy(s) / (sd(d) * Math.sqrt(ppy(s))); });
    def('upcapture', '상승포착', C8, '기준이 오른 칸에서의 평균 수익률 비율 (%)', ['s:가격', 's:기준가격'], 'num', (s, m) => { const [a, b] = retPairs(s, m), up = b.map((v, i) => i).filter((i) => b[i] > 0); return mean(up.map((i) => a[i])) / mean(up.map((i) => b[i])) * 100; });
    def('downcapture', '하락포착', C8, '기준이 내린 칸에서의 평균 수익률 비율 (%)', ['s:가격', 's:기준가격'], 'num', (s, m) => { const [a, b] = retPairs(s, m), dn = b.map((v, i) => i).filter((i) => b[i] < 0); return mean(dn.map((i) => a[i])) / mean(dn.map((i) => b[i])) * 100; });
    def('rsharpe', '이동샤프', C8, '최근 n칸으로 계산한 샤프비율', ['s:가격', 'n:창=252'], 'series', (s, n) => { const r = rets(s), o = roll(r, n, (w) => mean(w) * ppy(s) / (sd(w) * Math.sqrt(ppy(s)))); return mk(o.t, o.v, s); });
    def('rmaxdd', '이동최대낙폭', C8, '최근 n칸 안의 최대낙폭 (%)', ['s:가격', 'n:창=252'], 'series', (s, n) => roll(s, n, (w) => { let m = -Infinity, dd = 0; w.forEach((v) => { m = Math.max(m, v); dd = Math.min(dd, v / m - 1); }); return dd * 100; }));
    def('perf', '성과표', C8, '연복리·누적 수익률, 변동성, 샤프, 최대낙폭, 승률을 한 표에', ['s:가격', 'n:무위험이자율%=0'], 'table', (s, rf) => { const r = rets(s).v, a = vals(s); let m = -Infinity, dd = 0; a.forEach((v) => { m = Math.max(m, v); dd = Math.min(dd, v / m - 1); }); const vol = sd(r) * Math.sqrt(ppy(s));
        return table(['항목', '값'], [['기간', `${F.dayText(s.t[0])} ~ ${F.dayText(s.t[s.t.length - 1])} (${years(s).toFixed(2)}년)`], ['누적 수익률 %', (a[a.length - 1] / a[0] - 1) * 100], ['연복리 수익률 %', cagr(s) * 100], ['연변동성 %', vol * 100], ['샤프비율', (mean(r) * ppy(s) - rf / 100) / vol], ['최대낙폭 %', dd * 100], ['칼마비율', cagr(s) / Math.abs(dd)], ['승률 %', r.filter((v) => v > 0).length / r.length * 100], ['95% VaR %', -quantile(r, 0.05) * 100]], '성과표'); });

    // ---------------------------------------------------------------- 기술지표 (가격 자료. 고가·저가·거래량이 있으면 그것을 쓰고, 없으면 종가로 대신한다)
    const C9 = '기술지표';
    const H = (s) => s.h || s.v, L = (s) => s.l || s.v;
    const wilder = (s, n) => { const k = 1 / n; let e = NaN; return map(s, (v) => (e = ok(e) ? v * k + e * (1 - k) : v)); };
    def('rsi', 'RSI', C9, '상대강도지수 (Wilder, 0~100). 70 위면 과열, 30 아래면 침체', ['s:가격', 'n:창=14'], 'series', (s, n) => { const d = shiftCalc(s, 1, (a, b) => a - b), up = map(d, (v) => Math.max(v, 0)), dn = map(d, (v) => Math.max(-v, 0)), au = wilder(up, n), ad = wilder(dn, n); return mk(s.t, au.v.map((u, i) => (ok(u) && ok(ad.v[i]) ? (ad.v[i] === 0 ? 100 : 100 - 100 / (1 + u / ad.v[i])) : NaN)), s); });
    const ema = (s, n) => { const k = 2 / (n + 1); let e = NaN; return map(s, (v) => (e = ok(e) ? v * k + e * (1 - k) : v)); };
    def('macd', 'MACD', C9, 'MACD 선 (짧은 지수이동평균 − 긴 지수이동평균)', ['s:가격', 'n:짧게=12', 'n:길게=26'], 'series', (s, a, b) => { const x = ema(s, a), y = ema(s, b); return mk(s.t, x.v.map((v, i) => (ok(v) && ok(y.v[i]) ? v - y.v[i] : NaN)), s); });
    def('macdsig', 'MACD신호', C9, 'MACD 선의 지수이동평균 (신호선)', ['s:가격', 'n:짧게=12', 'n:길게=26', 'n:신호=9'], 'series', (s, a, b, c) => { const x = ema(s, a), y = ema(s, b); return ema(mk(s.t, x.v.map((v, i) => (ok(v) && ok(y.v[i]) ? v - y.v[i] : NaN)), s), c); });
    def('macdhist', 'MACD히스토그램', C9, 'MACD 선 − 신호선', ['s:가격', 'n:짧게=12', 'n:길게=26', 'n:신호=9'], 'series', (s, a, b, c) => { const x = ema(s, a), y = ema(s, b), m = mk(s.t, x.v.map((v, i) => (ok(v) && ok(y.v[i]) ? v - y.v[i] : NaN)), s), sig = ema(m, c); return mk(s.t, m.v.map((v, i) => (ok(v) && ok(sig.v[i]) ? v - sig.v[i] : NaN)), s); });
    def('bbu', '볼린저상단', C9, '이동평균 + k × 이동표준편차', ['s:가격', 'n:창=20', 'n:k=2'], 'series', (s, n, k) => roll(s, n, (w) => mean(w) + k * sd(w)));
    def('bbl', '볼린저하단', C9, '이동평균 − k × 이동표준편차', ['s:가격', 'n:창=20', 'n:k=2'], 'series', (s, n, k) => roll(s, n, (w) => mean(w) - k * sd(w)));
    def('bbw', '볼린저폭', C9, '(상단 − 하단) ÷ 이동평균 (%)', ['s:가격', 'n:창=20', 'n:k=2'], 'series', (s, n, k) => roll(s, n, (w) => 2 * k * sd(w) / mean(w) * 100));
    def('bbp', '볼린저위치', C9, '밴드 안의 위치 (0 하단, 1 상단)', ['s:가격', 'n:창=20', 'n:k=2'], 'series', (s, n, k) => roll(s, n, (w) => { const m = mean(w), d = sd(w); return (w[w.length - 1] - (m - k * d)) / (2 * k * d); }));
    def('atr', 'ATR', C9, '평균 진폭 (고가·저가·전일 종가로. 봉 자료가 아니면 종가 변화의 절댓값)', ['s:가격', 'n:창=14'], 'series', (s, n) => { const h = H(s), l = L(s), tr = mk(s.t, s.v.map((c, i) => (i === 0 || !ok(c) || !ok(s.v[i - 1]) ? NaN : Math.max(h[i] - l[i], Math.abs(h[i] - s.v[i - 1]), Math.abs(l[i] - s.v[i - 1])))), s); return wilder(tr, n); });
    def('stoch', '스토캐스틱', C9, '%K: 최근 n칸의 최고·최저 사이에서 종가의 위치 (0~100)', ['s:가격', 'n:창=14'], 'series', (s, n) => { const h = H(s), l = L(s); n = Math.max(1, Math.round(n)); return mk(s.t, s.v.map((c, i) => { if (i < n - 1 || !ok(c)) return NaN; let hi = -Infinity, lo = Infinity; for (let k = i - n + 1; k <= i; k++) { if (!ok(h[k]) || !ok(l[k])) return NaN; hi = Math.max(hi, h[k]); lo = Math.min(lo, l[k]); } return hi === lo ? 50 : (c - lo) / (hi - lo) * 100; }), s); });
    def('willr', '윌리엄스R', C9, '%R: 최근 n칸 최고가 대비 위치 (−100~0)', ['s:가격', 'n:창=14'], 'series', (s, n) => { const h = H(s), l = L(s); n = Math.max(1, Math.round(n)); return mk(s.t, s.v.map((c, i) => { if (i < n - 1 || !ok(c)) return NaN; let hi = -Infinity, lo = Infinity; for (let k = i - n + 1; k <= i; k++) { hi = Math.max(hi, h[k]); lo = Math.min(lo, l[k]); } return hi === lo ? -50 : (hi - c) / (hi - lo) * -100; }), s); });
    def('cci', 'CCI', C9, '상품채널지수: 대표가격이 이동평균에서 벗어난 정도 (±100 밖이면 과열·침체)', ['s:가격', 'n:창=20'], 'series', (s, n) => { const h = H(s), l = L(s), tp = mk(s.t, s.v.map((c, i) => (ok(c) ? (h[i] + l[i] + c) / 3 : NaN)), s); return roll(tp, n, (w) => { const m = mean(w), md = mean(w.map((v) => Math.abs(v - m))); return md ? (w[w.length - 1] - m) / (0.015 * md) : 0; }); });
    def('obv', 'OBV', C9, '거래량 누적 (오른 날 더하고 내린 날 뺀다). 거래량이 없는 자료면 빈값', ['s:가격'], 'series', (s) => { if (!s.vol) throw new Error('거래량이 있는 자료(Yahoo 종목)여야 합니다'); let t = 0; return mk(s.t, s.v.map((c, i) => { if (i === 0 || !ok(c) || !ok(s.v[i - 1])) return i === 0 ? 0 : NaN; t += c > s.v[i - 1] ? s.vol[i] : c < s.v[i - 1] ? -s.vol[i] : 0; return t; }), s); });
    def('mfi', 'MFI', C9, '자금흐름지수 (거래량을 반영한 RSI, 0~100)', ['s:가격', 'n:창=14'], 'series', (s, n) => { if (!s.vol) throw new Error('거래량이 있는 자료(Yahoo 종목)여야 합니다'); const h = H(s), l = L(s), tp = s.v.map((c, i) => (h[i] + l[i] + c) / 3), flow = tp.map((v, i) => (i === 0 ? NaN : v * s.vol[i] * Math.sign(v - tp[i - 1]))); n = Math.max(1, Math.round(n)); return mk(s.t, flow.map((_, i) => { if (i < n) return NaN; let pos = 0, neg = 0; for (let k = i - n + 1; k <= i; k++) { if (!ok(flow[k])) return NaN; if (flow[k] > 0) pos += flow[k]; else neg -= flow[k]; } return neg === 0 ? 100 : 100 - 100 / (1 + pos / neg); }), s); });
    def('roc', '변화율n', C9, 'n칸 전 대비 변화율 (%) — 모멘텀 지표', ['s:가격', 'n:칸=12'], 'series', (s, n) => shiftCalc(s, n, (a, b) => (b !== 0 ? (a / b - 1) * 100 : NaN)));
    def('adx', 'ADX', C9, '추세 강도 (0~100, 25 위면 추세장). 봉 자료가 아니면 종가로 대신', ['s:가격', 'n:창=14'], 'series', (s, n) => { const h = H(s), l = L(s), tr = [], pdm = [], mdm = []; for (let i = 0; i < s.v.length; i++) { if (i === 0 || !ok(s.v[i]) || !ok(s.v[i - 1])) { tr.push(NaN); pdm.push(NaN); mdm.push(NaN); continue; } const up = h[i] - h[i - 1], dn = l[i - 1] - l[i]; tr.push(Math.max(h[i] - l[i], Math.abs(h[i] - s.v[i - 1]), Math.abs(l[i] - s.v[i - 1]))); pdm.push(up > dn && up > 0 ? up : 0); mdm.push(dn > up && dn > 0 ? dn : 0); }
        const W = (a) => wilder(mk(s.t, a, s), n).v, atr = W(tr), pdi = W(pdm).map((v, i) => (atr[i] ? v / atr[i] * 100 : NaN)), mdi = W(mdm).map((v, i) => (atr[i] ? v / atr[i] * 100 : NaN)), dx = pdi.map((p, i) => (ok(p) && ok(mdi[i]) && p + mdi[i] ? Math.abs(p - mdi[i]) / (p + mdi[i]) * 100 : NaN)); return wilder(mk(s.t, dx, s), n); });
    def('psar', '파라볼릭SAR', C9, '파라볼릭 SAR (추세 반전 점). 봉 자료가 아니면 종가로 대신', ['s:가격', 'n:가속=0.02', 'n:최대=0.2'], 'series', (s, step, cap) => { const h = H(s), l = L(s), out = s.v.map(() => NaN); let up = true, sar = l[0], ep = h[0], af = step; for (let i = 1; i < s.v.length; i++) { if (!ok(s.v[i])) continue; sar = sar + af * (ep - sar); if (up) { if (l[i] < sar) { up = false; sar = ep; ep = l[i]; af = step; } else if (h[i] > ep) { ep = h[i]; af = Math.min(cap, af + step); } } else if (h[i] > sar) { up = true; sar = ep; ep = h[i]; af = step; } else if (l[i] < ep) { ep = l[i]; af = Math.min(cap, af + step); } out[i] = sar; } return mk(s.t, out, s); });
    def('ichimoku', '일목기준선', C9, '일목균형표의 기준선 (26칸 최고·최저 평균). 전환선은 창을 9로', ['s:가격', 'n:창=26'], 'series', (s, n) => { const h = H(s), l = L(s); n = Math.max(1, Math.round(n)); return mk(s.t, s.v.map((_, i) => { if (i < n - 1) return NaN; let hi = -Infinity, lo = Infinity; for (let k = i - n + 1; k <= i; k++) { if (!ok(h[k]) || !ok(l[k])) return NaN; hi = Math.max(hi, h[k]); lo = Math.min(lo, l[k]); } return (hi + lo) / 2; }), s); });
    def('vwma', '거래량가중평균', C9, '거래량으로 가중한 이동평균 (거래량 자료가 필요)', ['s:가격', 'n:창=20'], 'series', (s, n) => { if (!s.vol) throw new Error('거래량이 있는 자료(Yahoo 종목)여야 합니다'); n = Math.max(1, Math.round(n)); return mk(s.t, s.v.map((_, i) => { if (i < n - 1) return NaN; let pv = 0, vv = 0; for (let k = i - n + 1; k <= i; k++) { if (!ok(s.v[k])) return NaN; pv += s.v[k] * (s.vol[k] || 0); vv += s.vol[k] || 0; } return vv ? pv / vv : NaN; }), s); });

    // ---------------------------------------------------------------- 채권 (금리는 % 단위)
    const C10 = '채권';
    const price = (y, c, T, f) => { const n = Math.round(T * f), r = y / 100 / f, cp = c / 100 / f * 100; let p = 0; for (let k = 1; k <= n; k++) p += cp / (1 + r) ** k; return p + 100 / (1 + r) ** n; };
    def('bondprice', '채권가격', C10, '액면 100 기준 가격 (만기수익률·표면금리 %, 만기 년, 연 이자 횟수)', ['n:만기수익률', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (y, c, T, f) => price(y, c, T, f));
    def('ytm', '만기수익률', C10, '가격(액면 100 기준)에서 거꾸로 구한 만기수익률 (%)', ['n:가격', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (p, c, T, f) => { let lo = -5, hi = 100; for (let i = 0; i < 100; i++) { const mid = (lo + hi) / 2; if (price(mid, c, T, f) > p) lo = mid; else hi = mid; } return (lo + hi) / 2; });
    def('mduration', '수정듀레이션', C10, '금리 1%p 변화에 대한 가격 변화율의 근사 (년)', ['n:만기수익률', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (y, c, T, f) => { const h = 0.01; return -(price(y + h, c, T, f) - price(y - h, c, T, f)) / (2 * h) / price(y, c, T, f) * 100; });
    def('convexity', '컨벡시티', C10, '듀레이션으로 설명되지 않는 가격 곡률', ['n:만기수익률', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (y, c, T, f) => { const h = 0.01, p = price(y, c, T, f); return (price(y + h, c, T, f) + price(y - h, c, T, f) - 2 * p) / (p * (h / 100) ** 2); });
    def('pardur', '액면채권듀레이션', C10, '그 금리로 발행된 액면 채권의 수정듀레이션 흐름 (금리 자료, 만기 년)', ['s:금리', 'n:만기년=10', 'n:연횟수=2'], 'series', (s, T, f) => map(s, (y) => { const h = 0.01; return -(price(y + h, y, T, f) - price(y - h, y, T, f)) / (2 * h) / price(y, y, T, f) * 100; }));
    def('bondret', '채권수익률추정', C10, '금리 변화로 추정한 액면 채권의 칸 수익률 (%, 듀레이션·컨벡시티 근사 + 이자). 금리 자료, 만기 년', ['s:금리', 'n:만기년=10', 'n:연횟수=2'], 'series', (s, T, f) => { const d = shiftCalc(s, 1, (a, b) => a - b); return mk(s.t, s.v.map((y, i) => { const dy = d.v[i]; if (!ok(dy) || !ok(y)) return NaN; const y0 = y - dy, h = 0.01, p0 = price(y0, y0, T, f), D = -(price(y0 + h, y0, T, f) - price(y0 - h, y0, T, f)) / (2 * h) / p0 * 100, C = (price(y0 + h, y0, T, f) + price(y0 - h, y0, T, f) - 2 * p0) / (p0 * (h / 100) ** 2); return (-D * dy / 100 + 0.5 * C * (dy / 100) ** 2) * 100 + y0 / ppy(s); }), s); });
    def('spreadbp', '스프레드bp', C10, '두 금리의 차이를 bp로 ((자료1 − 자료2) × 100)', ['s:금리1', 's:금리2'], 'series', (a, b) => { const bv = alignTo(a, b); return mk(a.t, a.v.map((v, i) => (ok(v) && ok(bv[i]) ? (v - bv[i]) * 100 : NaN)), a); });
    def('fwd', '선도금리', C10, '두 만기의 금리에서 구한 선도금리 (%): 만기1부터 만기2까지의 기간 금리', ['s:금리1', 's:금리2', 'n:만기1', 'n:만기2'], 'series', (a, b, t1, t2) => { const bv = alignTo(a, b); return mk(a.t, a.v.map((v, i) => (ok(v) && ok(bv[i]) && t2 > t1 ? (((1 + bv[i] / 100) ** t2 / (1 + v / 100) ** t1) ** (1 / (t2 - t1)) - 1) * 100 : NaN)), a); });
    def('carry', '캐리롤다운', C10, '1년 보유 시 캐리(만기 금리 − 짧은 금리)와 롤다운(만기가 1년 짧은 금리와의 차 × 듀레이션)의 합 (%)', ['s:만기금리', 's:짧은금리', 's:한해짧은만기금리', 'n:만기년=10'], 'series', (a, b, c, T) => { const bv = alignTo(a, b), cv = alignTo(a, c); return mk(a.t, a.v.map((v, i) => { if (!ok(v) || !ok(bv[i]) || !ok(cv[i])) return NaN; const h = 0.01, D = -(price(v + h, v, T - 1, 2) - price(v - h, v, T - 1, 2)) / (2 * h) / price(v, v, T - 1, 2) * 100; return (v - bv[i]) + (v - cv[i]) * D; }), a); });
    def('breakeven', '손익분기인플레', C10, '명목 금리 − 실질 금리 (기대 인플레이션, %p)', ['s:명목금리', 's:실질금리'], 'series', (a, b) => { const bv = alignTo(a, b); return mk(a.t, a.v.map((v, i) => (ok(v) && ok(bv[i]) ? v - bv[i] : NaN)), a); });

    const api = { gammainc, chi2sf, fsf, normsf, hp, rets };
    if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.LabFormula2 = api;
})(typeof window !== 'undefined' ? window : globalThis);
