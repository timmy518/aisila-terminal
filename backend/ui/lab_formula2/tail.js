    def('var', 'VaR', C8, '지난 수익률 분포에서 (1−q)% 확률로 넘지 않는 손실 (%, 양수가 손실). q=0.05면 95% VaR', ['s:가격', 'n:q=0.05'], 'num', (s, q) => -quantile(rets(s).v, q) * 100);
    def('cvar', 'CVaR', C8, 'VaR를 넘는 손실의 평균 (%, 기대손실)', ['s:가격', 'n:q=0.05'], 'num', (s, q) => { const r = rets(s).v, cut = quantile(r, q); return -mean(r.filter((v) => v <= cut)) * 100; });
