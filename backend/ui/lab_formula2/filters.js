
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
