    P.snap = function (p) { return this.spec.xMode === 'date' ? Math.max(0, Math.min(this.xs.length - 1, Math.round(p))) : p; };
    P.xLabel = function (p) { return this.spec.xMode === 'date' ? dayText(this.xs[Math.round(p)]) : `${(+p.toFixed(2)).toLocaleString('en-US')}${this.spec.xUnit || ''}`; };
    P.xTicks = function (width) {
        const [v0, v1] = this.view, room = Math.max(2, Math.floor(width / 78));
        if (this.spec.xMode !== 'date') return niceTicks(v0, v1, room).map((v) => ({ pos: v, label: `${+v.toFixed(6)}${this.spec.xUnit || ''}` }));
        const a = Math.max(0, Math.ceil(v0)), b = Math.min(this.xs.length - 1, Math.floor(v1)), out = [];
        if (b < a) return out;
        const ym = (d) => { const x = new Date(d * 86400000); return [x.getUTCFullYear(), x.getUTCMonth()]; }, [y0, m0] = ym(this.xs[a]), [y1, m1] = ym(this.xs[b]), months = (y1 - y0) * 12 + (m1 - m0) + 1;
        const sparse = b > a && (this.xs[b] - this.xs[a]) / (b - a) >= 25, name = (d) => (sparse ? dayText(d).slice(0, 7) : dayText(d).slice(5));  // 월별·분기별 자료는 연-월로 적는다
        if (b - a + 1 <= room) { for (let i = a; i <= b; i++) out.push({ pos: i, label: name(this.xs[i]) }); return out; }
        if (months <= 2) { const step = Math.ceil((b - a + 1) / room); for (let i = a; i <= b; i += step) out.push({ pos: i, label: name(this.xs[i]) }); return out; }
        const mStep = [1, 2, 3, 6].find((s) => months / s <= room), yStep = mStep ? 0 : [1, 2, 5, 10, 20, 50].find((s) => (y1 - y0 + 1) / s <= room) || 100;
        let prev = a > 0 ? ym(this.xs[a - 1]) : null;
        for (let i = a; i <= b; i++) { const cur = ym(this.xs[i]);  // 달(또는 해)이 바뀌는 첫 칸에 눈금을 둔다
            if (prev && (cur[0] !== prev[0] || cur[1] !== prev[1])) { if (mStep) { if (cur[1] % mStep === 0) out.push({ pos: i, label: cur[1] === 0 ? String(cur[0]) : `${cur[1] + 1}월` }); } else if (cur[0] !== prev[0] && cur[0] % yStep === 0) out.push({ pos: i, label: String(cur[0]) }); }
            prev = cur; }
        return out;
    };
