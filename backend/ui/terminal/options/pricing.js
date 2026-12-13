
    // 블랙-숄즈 (금리 4%, 배당 없음으로 단순화). 시뮬레이션과 감마 계산에 쓴다
    const RATE = 0.04;
    const normPdf = (x) => Math.exp(-x * x / 2) / 2.5066282746310002;
    function normCdf(x) {
        const t = 1 / (1 + 0.2316419 * Math.abs(x)), poly = t * (0.31938153 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))));
        const tail = normPdf(x) * poly;
        return x >= 0 ? 1 - tail : tail;
    }
    function bsPrice(kind, S, K, T, iv) {
        if (T <= 0 || iv <= 0) return Math.max(0, kind === 'C' ? S - K : K - S);
        const sd = iv * Math.sqrt(T), d1 = (Math.log(S / K) + (RATE + iv * iv / 2) * T) / sd, d2 = d1 - sd;
        return kind === 'C' ? S * normCdf(d1) - K * Math.exp(-RATE * T) * normCdf(d2) : K * Math.exp(-RATE * T) * normCdf(-d2) - S * normCdf(-d1);
    }
    const bsGamma = (S, K, T, iv) => T <= 0 || iv <= 0 ? 0 : normPdf((Math.log(S / K) + (RATE + iv * iv / 2) * T) / (iv * Math.sqrt(T))) / (S * iv * Math.sqrt(T));
