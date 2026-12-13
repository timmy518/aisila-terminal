    function paintLabGrid(chart, g, pane, {pr, r, axes, ranges, ys, ticks, xAt, dim, line, accent}) {
        g.strokeStyle = '#2c2c2c'; g.lineWidth = 1; g.strokeRect(pr.x + 0.5, r.y + 0.5, pr.w - 1, r.h - 1);
        // 세로 눈금: 축마다 한 줄 (같은 쪽 2번째 축부터는 바깥으로). 가로 눈금선은 첫 축 것만.
        // 축이 둘 이상이면 눈금 글자를 그 축 자료의 색으로 (축에 자료가 여럿이면 첫 자료 색) — 어느 축이 어느 자료 것인지 바로 보이게
        const many = axes.length > 1, gridAxis = axes.find((a) => ranges[a]);
        axes.forEach((a) => {
            const q = ranges[a]; if (!q) return;
            const list = q.log ? logTicks(q.lo, q.hi) : niceTicks(q.lo, q.hi, Math.max(2, Math.floor(r.h / 44)));
            const side = sideOf(a), off = chart.slotOffset((pane._slot && pane._slot[a]) || 1), tx = side === 'l' ? pr.x - 5 - off : pr.x + pr.w + 5 + off;
            const owner = pane.series.find((s) => axisOf(s) === a), col = many && owner ? owner.color : dim;
            g.textAlign = side === 'l' ? 'right' : 'left'; g.fillStyle = col;
            if (off) { g.strokeStyle = col; g.globalAlpha = 0.5; const ex = side === 'l' ? pr.x - off - 1 : pr.x + pr.w + off + 1; g.beginPath(); g.moveTo(Math.round(ex) + 0.5, r.y); g.lineTo(Math.round(ex) + 0.5, r.y + r.h); g.stroke(); g.globalAlpha = 1; }  // 바깥 축의 경계선
            list.forEach((v) => { const y = ys[a](v); if (y < r.y + 5 || y > r.y + r.h - 5) return; if (a === gridAxis) { g.strokeStyle = line; g.beginPath(); g.moveTo(pr.x, Math.round(y) + 0.5); g.lineTo(pr.x + pr.w, Math.round(y) + 0.5); g.stroke(); } g.fillStyle = col; g.fillText(fmt(v, q.hi - q.lo), tx, y); });
            if (q.log) { g.fillStyle = accent; g.fillText('로그', tx, r.y + 8); }
        });
        ticks.forEach((t) => { const x = Math.round(xAt(t.pos)) + 0.5; if (x > pr.x && x < pr.x + pr.w) { g.strokeStyle = '#191919'; g.beginPath(); g.moveTo(x, r.y); g.lineTo(x, r.y + r.h); g.stroke(); } });
    }
