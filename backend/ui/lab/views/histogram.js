    function labHistogram(v, pick, empty) {
        const a = pick(v.x); if (!a) return empty('분포: 오른쪽 "보기"에서 자료를 고르세요');
        const vals = asWhat(a.s).v.filter((x) => isFinite(x)), bins = Math.max(5, Math.min(200, Math.round(v.bins) || 40)); if (vals.length < 5) return empty('분포: 값이 5개가 안 됩니다');
        const lo = Math.min(...vals), hi = Math.max(...vals), w = (hi - lo) / bins || 1, count = new Array(bins).fill(0);
        vals.forEach((x) => { count[Math.min(bins - 1, Math.floor((x - lo) / w))]++; });
        const q = (p) => F.stats.quantile(vals, p), m = F.stats.mean(vals), sd = F.stats.sd(vals), what = v.what === 'ret' ? ' (수익률 %)' : '';
        return { spec: { xMode: 'number', xUnit: '', panes: [{ log: { l: false }, series: [{ name: `${a.it.var} ${a.it.name}${what} · 빈도`, color: a.it.color, type: 'bar', axis: 'l', x: count.map((_, i) => lo + (i + 0.5) * w), y: count }] }] },
            html: tableHtml({ cols: ['항목', '값'], rows: [['관측 수', vals.length], ['평균', m], ['표준편차', sd], ['왜도', vals.length > 2 ? F.stats.mean(vals.map((x) => ((x - m) / sd) ** 3)) : NaN], ['초과첨도', vals.length > 3 ? F.stats.mean(vals.map((x) => ((x - m) / sd) ** 4)) - 3 : NaN], ['최소', lo], ['5%', q(0.05)], ['25%', q(0.25)], ['중앙값', q(0.5)], ['75%', q(0.75)], ['95%', q(0.95)], ['최대', hi]] }, `분포 · 칸 ${bins}개`) };
    }
