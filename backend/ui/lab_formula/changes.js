    const C2 = '변환';
    def('diff', '차분', C2, 'n칸 전 값과의 차이', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => a - b));
    def('pct', '변화율', C2, 'n칸 전 대비 변화율 (%)', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => (b !== 0 ? (a / b - 1) * 100 : NaN)));
    def('logret', '로그수익률', C2, 'n칸 전 대비 로그 변화 (%)', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => (a > 0 && b > 0 ? Math.log(a / b) * 100 : NaN)));
    def('cumsum', '누적합', C2, '처음부터 더해 간 값', ['s:자료'], 'series', (s) => { let t = 0; return map(s, (v) => (t += v)); });
    def('cumprod', '누적곱', C2, '처음부터 곱해 간 값', ['s:자료'], 'series', (s) => { let t = 1; return map(s, (v) => (t *= v)); });
