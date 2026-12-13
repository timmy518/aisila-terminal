    function paintLabPath(g, s, a, b, xAt, y, r) {
        g.beginPath(); let pen = false, firstX = 0, lastX = 0, prevY = 0;
        for (let k = a; k < b; k++) { const x = xAt(s._pos[k]), yy = y(s.y[s._idx[k]]); if (!finite(yy)) continue; if (!pen) { g.moveTo(x, yy); firstX = x; pen = true; } else { if (s.type === 'step') g.lineTo(x, prevY); g.lineTo(x, yy); } lastX = x; prevY = yy; }
        g.stroke();
        if (s.type === 'area' && pen) { g.lineTo(lastX, r.y + r.h); g.lineTo(firstX, r.y + r.h); g.closePath(); g.globalAlpha = 0.14; g.fill(); g.globalAlpha = 1; }
    }
