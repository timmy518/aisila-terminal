
    // ---------------------------------------------------------------- 채권 (금리는 % 단위)
    const C10 = '채권';
    const price = (y, c, T, f) => { const n = Math.round(T * f), r = y / 100 / f, cp = c / 100 / f * 100; let p = 0; for (let k = 1; k <= n; k++) p += cp / (1 + r) ** k; return p + 100 / (1 + r) ** n; };
    def('bondprice', '채권가격', C10, '액면 100 기준 가격 (만기수익률·표면금리 %, 만기 년, 연 이자 횟수)', ['n:만기수익률', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (y, c, T, f) => price(y, c, T, f));
    def('ytm', '만기수익률', C10, '가격(액면 100 기준)에서 거꾸로 구한 만기수익률 (%)', ['n:가격', 'n:표면금리', 'n:만기년', 'n:연횟수=2'], 'num', (p, c, T, f) => { let lo = -5, hi = 100; for (let i = 0; i < 100; i++) { const mid = (lo + hi) / 2; if (price(mid, c, T, f) > p) lo = mid; else hi = mid; } return (lo + hi) / 2; });
