
    // ---------------------------------------------------------------- 섹터 히트맵

    let sectors = [], sectorTf = 'd1', mapRows = [];
    const mapBySym = new Map();
    const TF_CAP = { d1: 3, d5: 6, d20: 12 };  // 종목 지도에서 이 등락률(%)이면 색이 가장 진해진다
    const signed = (pct) => pct == null ? '–' : (pct > 0 ? '+' : '') + pct.toFixed(2);

    // 면적 비례 사각형 배치 (squarified treemap). items는 값(v) 내림차순
    function squarify(items, x, y, w, h) {
        if (w <= 0 || h <= 0 || !items.length) return [];
        const total = items.reduce((sum, it) => sum + it.v, 0);
        let rest = items.map((it) => ({ ...it, area: it.v / total * w * h }));
        const out = [];
        while (rest.length) {
            const side = Math.min(w, h);
            const worst = (row) => {
                const sum = row.reduce((s, b) => s + b.area, 0);
                return Math.max(side * side * Math.max(...row.map((b) => b.area)) / (sum * sum), sum * sum / (side * side * Math.min(...row.map((b) => b.area))));
            };
            let n = 1;
            while (n < rest.length && worst(rest.slice(0, n + 1)) <= worst(rest.slice(0, n))) n++;
            const row = rest.slice(0, n), sum = row.reduce((s, b) => s + b.area, 0);
            if (w >= h) {
                const rw = sum / h; let cy = y;
                row.forEach((b) => { out.push({ ...b, x, y: cy, w: rw, h: b.area / rw }); cy += b.area / rw; });
                x += rw; w -= rw;
            } else {
                const rh = sum / w; let cx = x;
                row.forEach((b) => { out.push({ ...b, x: cx, y, w: b.area / rh, h: rh }); cx += b.area / rh; });
                y += rh; h -= rh;
            }
            rest = rest.slice(n);
        }
        return out;
    }

    function heatColor(pct, cap) {
        const base = [38, 40, 45], target = pct >= 0 ? [48, 204, 90] : [246, 53, 56];
        const t = pct == null ? 0 : Math.min(1, Math.abs(pct) / cap);
        return `rgb(${base.map((c, i) => Math.round(c + (target[i] - c) * t)).join(',')})`;
    }

    function groupBy(rows, key) {
        const groups = new Map();
        rows.forEach((r) => { if (!groups.has(r[key])) groups.set(r[key], []); groups.get(r[key]).push(r); });
        return [...groups].map(([name, items]) => ({ name, items, v: items.reduce((sum, r) => sum + r.w, 0) })).sort((a, b) => b.v - a.v);
    }
