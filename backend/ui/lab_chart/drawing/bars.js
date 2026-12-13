    function paintLabBars(g, s, a, b, xAt, y, bw, ranges, bars) {
        const q = ranges[axisOf(s)], base = y(q.log ? q.lo : Math.max(q.lo, Math.min(0, q.hi))), each = bw / bars.length, off = bars.indexOf(s) * each - bw / 2;
        for (let k = a; k < b; k++) { const yy = y(s.y[s._idx[k]]); if (finite(yy)) g.fillRect(xAt(s._pos[k]) + off, Math.min(yy, base), Math.max(1, each - (each > 3 ? 1 : 0)), Math.max(1, Math.abs(base - yy))); }
    }
