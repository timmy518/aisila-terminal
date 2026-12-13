
    // ---------------------------------------------------------------- 성과·위험 (가격 자료를 넣는다)
    const C8 = '성과·위험';
    const years = (s) => { const t = s.t.filter((_, i) => ok(s.v[i])); return t.length > 1 ? (t[t.length - 1] - t[0]) / 365.25 : NaN; };
    const cagr = (s) => { const a = vals(s); return a.length > 1 && a[0] > 0 ? (a[a.length - 1] / a[0]) ** (1 / years(s)) - 1 : NaN; };
    def('cagr', '연복리수익률', C8, '처음부터 끝까지의 연 복리 수익률 (%)', ['s:가격'], 'num', (s) => cagr(s) * 100);
    def('totret', '누적수익률', C8, '처음 대비 끝의 수익률 (%)', ['s:가격'], 'num', (s) => { const a = vals(s); return (a[a.length - 1] / a[0] - 1) * 100; });
    def('annret', '연평균수익률', C8, '칸 수익률 평균 × 한 해의 칸 수 (산술, %)', ['s:가격'], 'num', (s) => mean(rets(s).v) * ppy(s) * 100);
    def('annvol', '연변동성', C8, '칸 수익률 표준편차 × √(한 해의 칸 수) (%)', ['s:가격'], 'num', (s) => sd(rets(s).v) * Math.sqrt(ppy(s)) * 100);
