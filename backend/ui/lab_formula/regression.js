    // 최소제곱 회귀. X는 설명변수 열들의 배열(상수항은 여기서 붙인다). 가중치 w는 선택
    function ols(y, X, w) {
        const n = y.length, k = X.length + 1, cols = [y.map(() => 1)].concat(X), ws = w || y.map(() => 1);
        const A = Array.from({ length: k }, () => new Array(k + 1).fill(0));
        for (let r = 0; r < k; r++) { for (let c = 0; c < k; c++) { let t = 0; for (let i = 0; i < n; i++) t += ws[i] * cols[r][i] * cols[c][i]; A[r][c] = t; } let t = 0; for (let i = 0; i < n; i++) t += ws[i] * cols[r][i] * y[i]; A[r][k] = t; }
        const inv = Array.from({ length: k }, (_, r) => Array.from({ length: k }, (_, c) => (r === c ? 1 : 0)));
        for (let c = 0; c < k; c++) {  // 가우스-조르당 소거 (역행렬도 같이 구한다: 표준오차에 쓴다)
            let p = c; for (let r = c + 1; r < k; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
            if (Math.abs(A[p][c]) < 1e-12) throw new Error('회귀를 계산할 수 없습니다 (설명변수가 서로 겹치거나 값이 모자랍니다)');
            [A[c], A[p]] = [A[p], A[c]]; [inv[c], inv[p]] = [inv[p], inv[c]];
            const d = A[c][c]; for (let j = 0; j <= k; j++) A[c][j] /= d; for (let j = 0; j < k; j++) inv[c][j] /= d;
            for (let r = 0; r < k; r++) if (r !== c) { const f = A[r][c]; if (f) { for (let j = 0; j <= k; j++) A[r][j] -= f * A[c][j]; for (let j = 0; j < k; j++) inv[r][j] -= f * inv[c][j]; } }
        }
        const beta = A.map((row) => row[k]), fit = y.map((_, i) => beta.reduce((t, b, j) => t + b * cols[j][i], 0)), sw = sum(ws);
        const my = y.reduce((t, v, i) => t + ws[i] * v, 0) / sw;
        let sse = 0, sst = 0; for (let i = 0; i < n; i++) { sse += ws[i] * (y[i] - fit[i]) ** 2; sst += ws[i] * (y[i] - my) ** 2; }
        const df = n - k, s2 = df > 0 ? sse / df : NaN, se = inv.map((row, j) => Math.sqrt(s2 * row[j])), tv = beta.map((b, j) => b / se[j]);
        return { beta, se, t: tv, p: tv.map((v) => (df > 0 ? 2 * (1 - tcdf(Math.abs(v), df)) : NaN)), r2: sst > 0 ? 1 - sse / sst : NaN, n, df, fit, resid: y.map((v, i) => v - fit[i]) };
    }
    const polyX = (n, deg) => Array.from({ length: deg }, (_, d) => Array.from({ length: n }, (_, i) => i ** (d + 1)));  // 0,1,2…를 x로 한 다항식 항들
