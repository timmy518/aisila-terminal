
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
