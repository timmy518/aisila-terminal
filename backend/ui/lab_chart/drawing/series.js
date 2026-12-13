    function paintLabSeries(g, pane, r, ranges, ys, xAt, unit, v0, v1) {
        const bars = pane.series.filter((s) => s.type === 'bar');
        pane.series.forEach((s) => {
            if (!ranges[axisOf(s)]) return;
            const y = ys[axisOf(s)], a = Math.max(0, lowerBound(s._pos, v0) - 1), b = Math.min(s._pos.length, lowerBound(s._pos, v1) + 2);
            g.strokeStyle = g.fillStyle = s.color; g.lineWidth = s.width || 1.5;
            const bw = Math.max(1, unit * s._gap * 0.72);
            if (s.type === 'candle' && s.o && s.h && s.l) {
                paintLabCandles(g, s, a, b, xAt, y, bw);
            } else if (s.type === 'bar') {
                paintLabBars(g, s, a, b, xAt, y, bw, ranges, bars);
            } else if (s.type === 'dots') {
                for (let k = a; k < b; k++) { const yy = y(s.y[s._idx[k]]); if (finite(yy)) { g.beginPath(); g.arc(xAt(s._pos[k]), yy, 2.2, 0, 6.2832); g.fill(); } }
            } else {
                paintLabPath(g, s, a, b, xAt, y, r);
            }
        });
    }
