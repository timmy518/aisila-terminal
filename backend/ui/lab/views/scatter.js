    function labScatter(v, pick, empty) {
        const a = pick(v.x), b = pick(v.y); if (!a || !b) return empty('산점도: 오른쪽 "보기"에서 가로·세로 자료를 고르세요');
        const [xs, ys] = (() => { const A = asWhat(a.s), B = asWhat(b.s), bv = F.alignTo(A, B), x = [], y = []; A.v.forEach((val, i) => { if (isFinite(val) && isFinite(bv[i])) { x.push(val); y.push(bv[i]); } }); return [x, y]; })();
        if (xs.length < 3) return empty('산점도: 같은 날짜에 값이 있는 쌍이 3개가 안 됩니다');
        const r = F.stats.ols(ys, [xs]), lo = Math.min(...xs), hi = Math.max(...xs), corr = F.stats.pearson(xs, ys), what = v.what === 'ret' ? ' (수익률 %)' : '';
        return { spec: { xMode: 'number', xUnit: '', panes: [{ log: { l: false }, series: [{ name: `${b.it.var} ${b.it.name}${what}`, color: b.it.color, type: 'dots', axis: 'l', x: xs, y: ys }, { name: '회귀선', color: '#888', type: 'line', axis: 'l', x: [lo, hi], y: [r.beta[0] + r.beta[1] * lo, r.beta[0] + r.beta[1] * hi] }] }] },
            html: tableHtml({ cols: ['항목', '값'], rows: [['가로', `${a.it.var} ${a.it.name}${what}`], ['세로', `${b.it.var} ${b.it.name}${what}`], ['쌍의 수', xs.length], ['상관계수', corr], ['기울기', r.beta[1]], ['절편', r.beta[0]], ['결정계수', r.r2], ['기울기 유의확률', r.p[1]]] }, '산점도 · 가로축이 ' + a.it.var + ', 세로축이 ' + b.it.var) };
    }
