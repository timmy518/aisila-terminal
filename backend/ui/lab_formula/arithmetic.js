    def('log', '로그', C2, '자연로그', ['s:자료'], 'series', (s) => map(s, (v) => (v > 0 ? Math.log(v) : NaN)));
    def('exp', '지수', C2, 'e의 거듭제곱', ['s:자료'], 'series', (s) => map(s, Math.exp));
    def('sqrt', '제곱근', C2, '제곱근', ['s:자료'], 'series', (s) => map(s, (v) => (v >= 0 ? Math.sqrt(v) : NaN)));
    def('abs', '절댓값', C2, '절댓값', ['s:자료'], 'series', (s) => map(s, Math.abs));
