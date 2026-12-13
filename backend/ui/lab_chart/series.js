    P.set = function (spec, keepView) {
        const full = this.full(), zoomed = Math.abs(this.view[0] - full[0]) > 1e-9 || Math.abs(this.view[1] - full[1]) > 1e-9;  // 전체를 보고 있었으면 새 자료가 와도 전체를 보여 준다
        const before = keepView && zoomed && this.xs.length ? this.range() : null, mode = this.spec.xMode;
        this.spec = { xMode: spec.xMode || 'date', xUnit: spec.xUnit || '', panes: spec.panes || [], marks: spec.marks || [] };
        this.sides = { l: 0, r: 0 };
        const all = new Set(); let lo = Infinity, hi = -Infinity;
        this.spec.panes.forEach((p) => {
            const used = [...new Set(p.series.map(axisOf))];
            ['l', 'r'].forEach((side) => { const mine = used.filter((a) => sideOf(a) === side).sort((a, b) => slotOf(a) - slotOf(b)); this.sides[side] = Math.max(this.sides[side], mine.length); });
            p._axes = used.slice().sort(byAxis);
            // 쪽마다 쓰는 축을 안쪽부터 차례로 앉힌다 (l·l3 만 쓰면 l3 도 두 번째 줄에) — 축 이름(l3)과 그림 자리(2번째 줄)를 따로 둔다
            p._slot = {}; ['l', 'r'].forEach((side) => p._axes.filter((a) => sideOf(a) === side).sort((a, b) => slotOf(a) - slotOf(b)).forEach((a, k) => { p._slot[a] = k + 1; }));
            p.series.forEach((s) => { s.x.forEach((x, i) => { if (finite(s.y[i])) { all.add(x); if (x < lo) lo = x; if (x > hi) hi = x; } }); });
        });
        if (!this.sides.l && !this.sides.r) this.sides.l = 1;
        this.xs = Array.from(all).sort((a, b) => a - b);
        this.numRange = !finite(lo) ? [0, 1] : lo < hi ? [lo - (hi - lo) * 0.02, hi + (hi - lo) * 0.02] : [lo - 1, hi + 1];
        // 자료마다 가로 위치를 미리 구해 둔다 (날짜 축이면 '몇 번째 날인지'). _gap은 이웃한 값 사이의 보통 간격: 막대·봉의 너비에 쓴다
        this.spec.panes.forEach((p) => p.series.forEach((s) => {
            const pos = [], idx = []; s.x.forEach((x, i) => { if (finite(s.y[i])) { pos.push(this.spec.xMode === 'date' ? lowerBound(this.xs, x) : x); idx.push(i); } });
            const gaps = []; for (let k = 1; k < pos.length; k++) gaps.push(pos[k] - pos[k - 1]);
            gaps.sort((a, b) => a - b);
            s._pos = pos; s._idx = idx; s._gap = gaps.length ? gaps[gaps.length >> 1] || 1 : 1;
        }));
        if (before && mode === this.spec.xMode && this.xs.length) this.setRange(before[0], before[1]); else this.fit();
    };

