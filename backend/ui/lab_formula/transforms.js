    const C2 = '변환';
    def('diff', '차분', C2, 'n칸 전 값과의 차이', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => a - b));
    def('pct', '변화율', C2, 'n칸 전 대비 변화율 (%)', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => (b !== 0 ? (a / b - 1) * 100 : NaN)));
    def('logret', '로그수익률', C2, 'n칸 전 대비 로그 변화 (%)', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => (a > 0 && b > 0 ? Math.log(a / b) * 100 : NaN)));
    def('cumsum', '누적합', C2, '처음부터 더해 간 값', ['s:자료'], 'series', (s) => { let t = 0; return map(s, (v) => (t += v)); });
    def('cumprod', '누적곱', C2, '처음부터 곱해 간 값', ['s:자료'], 'series', (s) => { let t = 1; return map(s, (v) => (t *= v)); });
    def('rebase', '기준100', C2, '기준일의 값을 100(또는 지정값)으로 맞춘다. 기준일을 비우면 처음 값', ['s:자료', 't:기준일?', 'n:기준값=100'], 'series', (s, d, base) => {
        const i = d ? indexAt(s, toDay(d)) : s.v.findIndex(ok); if (i < 0 || !ok(s.v[i]) || s.v[i] === 0) throw new Error('기준일에 값이 없습니다'); const b = s.v[i]; return map(s, (v) => v / b * base); });
    def('since', '기준일대비', C2, '기준일의 값과의 차이 (기준일이 0이 된다). 기준일을 비우면 처음 값', ['s:자료', 't:기준일?'], 'series', (s, d) => {
        const i = d ? indexAt(s, toDay(d)) : s.v.findIndex(ok); if (i < 0 || !ok(s.v[i])) throw new Error('기준일에 값이 없습니다'); const b = s.v[i]; return map(s, (v) => v - b); });
    def('zscore', '표준화', C2, '(값 − 평균) ÷ 표준편차', ['s:자료'], 'series', (s) => { const a = vals(s), m = mean(a), d = sd(a); return map(s, (v) => (v - m) / d); });
    def('minmax', '정규화', C2, '최소를 0, 최대를 1로', ['s:자료'], 'series', (s) => { const a = vals(s), lo = Math.min(...a), hi = Math.max(...a); return map(s, (v) => (v - lo) / (hi - lo)); });
    def('rank', '순위', C2, '작은 값부터 매긴 순위', ['s:자료'], 'series', (s) => { const idx = s.v.map((v, i) => i).filter((i) => ok(s.v[i])), r = ranks(idx.map((i) => s.v[i])), out = s.v.map(() => NaN); idx.forEach((i, k) => { out[i] = r[k]; }); return mk(s.t, out, s); });
    def('pctrank', '백분위순위', C2, '전체에서 몇 % 위치인지 (0~100)', ['s:자료'], 'series', (s) => { const a = sorted(vals(s)); return map(s, (v) => { let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] <= v) lo = m + 1; else hi = m; } return lo / a.length * 100; }); });
    def('log', '로그', C2, '자연로그', ['s:자료'], 'series', (s) => map(s, (v) => (v > 0 ? Math.log(v) : NaN)));
    def('exp', '지수', C2, 'e의 거듭제곱', ['s:자료'], 'series', (s) => map(s, Math.exp));
    def('sqrt', '제곱근', C2, '제곱근', ['s:자료'], 'series', (s) => map(s, (v) => (v >= 0 ? Math.sqrt(v) : NaN)));
    def('abs', '절댓값', C2, '절댓값', ['s:자료'], 'series', (s) => map(s, Math.abs));
    def('lag', '시차', C2, 'n칸 늦춘다 (n칸 전의 값을 오늘 자리에). 음수면 앞당긴다', ['s:자료', 'n:칸=1'], 'series', (s, n) => { n = Math.round(n); return mk(s.t, s.v.map((_, i) => (i - n >= 0 && i - n < s.v.length ? s.v[i - n] : NaN)), s); });
    def('shift', '날짜이동', C2, '날짜를 통째로 며칠 옮긴다 (양수면 뒤로)', ['s:자료', 'n:일수'], 'series', (s, n) => mk(s.t.map((d) => d + Math.round(n)), s.v.slice(), s));
    def('slice', '구간', C2, '시작일부터 끝일까지만 남긴다', ['s:자료', 't:시작?', 't:끝?'], 'series', (s, a, b) => { const lo = a ? toDay(a) : -Infinity, hi = b ? toDay(b) : Infinity, keep = s.t.map((d, i) => i).filter((i) => s.t[i] >= lo && s.t[i] <= hi); const o = mk(keep.map((i) => s.t[i]), keep.map((i) => s.v[i]), s); ['o', 'h', 'l'].forEach((k) => { if (s[k]) o[k] = keep.map((i) => s[k][i]); }); return o; });
    def('clip', '자르기', C2, '아래·위 한계를 넘는 값을 한계값으로', ['s:자료', 'n:아래', 'n:위'], 'series', (s, lo, hi) => map(s, (v) => Math.min(hi, Math.max(lo, v))));
    def('winsor', '이상값자르기', C2, '양쪽 끝 p 비율의 값을 그 경계값으로', ['s:자료', 'n:p=0.01'], 'series', (s, p) => { const a = vals(s), lo = quantile(a, p), hi = quantile(a, 1 - p); return map(s, (v) => Math.min(hi, Math.max(lo, v))); });
    def('fill', '빈값채우기', C2, '빈칸을 바로 앞의 값으로', ['s:자료'], 'series', (s) => { let lastv = NaN; return mk(s.t, s.v.map((v) => (ok(v) ? (lastv = v) : lastv)), s); });
    def('resample', '주기변환', C2, "주기를 바꾼다: 'W' 주, 'M' 월, 'Q' 분기, 'A' 연. 방법: 'last' 마지막, 'mean' 평균, 'sum' 합, 'first', 'max', 'min'", ['s:자료', 't:주기=M', 't:방법=last'], 'series', (s, to, how) => resample(s, String(to).toUpperCase(), how));
    def('yoy', '전년비', C2, '1년 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 365));
    def('qoq', '전분기비', C2, '3개월 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 91));
    def('mom', '전월비', C2, '1개월 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 30));
    def('if', '조건', C2, '조건이 참(0이 아님)이면 앞의 값, 아니면 뒤의 값', ['s:조건', 's:참일때', 's:거짓일때'], 'series', null);  // 계산은 아래 call()에서 따로 한다
    def('high', '고가', C2, '봉 자료의 고가', ['s:자료'], 'series', (s) => mk(s.t, (s.h || s.v).slice(), s));
    def('low', '저가', C2, '봉 자료의 저가', ['s:자료'], 'series', (s) => mk(s.t, (s.l || s.v).slice(), s));
    def('open', '시가', C2, '봉 자료의 시가', ['s:자료'], 'series', (s) => mk(s.t, (s.o || s.v).slice(), s));

