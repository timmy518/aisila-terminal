    function paintLabCursor(chart, g, {pr, rects, v0, v1, xAt, h, bright}) {
        // 십자선
        if (chart.hover && !chart.drag && chart.hover.x >= pr.x && chart.hover.x <= pr.x + pr.w) {
            const p = chart.snap(v0 + (chart.hover.x - pr.x) / pr.w * (v1 - v0)), x = Math.round(xAt(p)) + 0.5;
            g.strokeStyle = '#666'; g.lineWidth = 1; g.setLineDash([2, 3]);
            g.beginPath(); g.moveTo(x, PAD.top); g.lineTo(x, h - PAD.bottom); g.stroke();
            const r = rects.find((q) => chart.hover.y >= q.y && chart.hover.y <= q.y + q.h);
            if (r) { g.beginPath(); g.moveTo(pr.x, Math.round(chart.hover.y) + 0.5); g.lineTo(pr.x + pr.w, Math.round(chart.hover.y) + 0.5); g.stroke(); }
            g.setLineDash([]);
            const label = chart.xLabel(p), tw = g.measureText(label).width + 10, bx = Math.max(pr.x, Math.min(pr.x + pr.w - tw, x - tw / 2));
            g.fillStyle = bright; g.fillRect(bx, h - PAD.bottom + 1, tw, PAD.bottom - 2); g.fillStyle = '#000'; g.textAlign = 'center'; g.fillText(label, bx + tw / 2, h - PAD.bottom / 2);
        }
    }
