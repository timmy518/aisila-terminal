    function paintLabCandles(g, s, a, b, xAt, y, bw) {
        const up = css('--text-up', '#22dd66'), down = css('--text-down', '#ff4444');
        for (let k = a; k < b; k++) {
            const i = s._idx[k], x = xAt(s._pos[k]);
            if (![s.h[i], s.l[i], s.o[i], s.y[i]].every(v => finite(y(v)))) continue;
            const col = s.y[i] >= s.o[i] ? up : down;
            g.strokeStyle = g.fillStyle = col;
            g.lineWidth = 1;
            g.beginPath(); g.moveTo(Math.round(x) + 0.5, y(s.h[i])); g.lineTo(Math.round(x) + 0.5, y(s.l[i])); g.stroke();
            if (bw >= 3) { const top = y(Math.max(s.o[i], s.y[i])), bot = y(Math.min(s.o[i], s.y[i])); g.fillRect(Math.round(x - bw / 2), top, Math.max(1, Math.round(bw)), Math.max(1, bot - top)); } }
    }
