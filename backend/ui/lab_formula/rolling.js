    def('cummax', '누적최대', C3, '처음부터 지금까지의 최대', ['s:자료'], 'series', (s) => { let m = -Infinity; return map(s, (v) => (m = Math.max(m, v))); });
    def('cummin', '누적최소', C3, '처음부터 지금까지의 최소', ['s:자료'], 'series', (s) => { let m = Infinity; return map(s, (v) => (m = Math.min(m, v))); });
    def('cummean', '누적평균', C3, '처음부터 지금까지의 평균', ['s:자료'], 'series', (s) => { let t = 0, n = 0; return map(s, (v) => (t += v) / ++n); });
    def('drawdown', '낙폭', C3, '직전 최고점 대비 하락률 (%)', ['s:자료'], 'series', (s) => { let m = -Infinity; return map(s, (v) => { m = Math.max(m, v); return (v / m - 1) * 100; }); });

