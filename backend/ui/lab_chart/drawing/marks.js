    function paintLabMarks(chart, g, n, pr, r, xAt, accent) {
        // 표시선 (기준일, 사건 날짜 등)
        chart.spec.marks.forEach((m) => { const p = chart.spec.xMode === 'date' ? lowerBound(chart.xs, m.x) : m.x, x = Math.round(xAt(p)) + 0.5; g.strokeStyle = m.color || accent; g.setLineDash([3, 3]); g.lineWidth = 1; g.beginPath(); g.moveTo(x, r.y); g.lineTo(x, r.y + r.h); g.stroke(); g.setLineDash([]);
            if (n === 0 && m.label) { g.fillStyle = m.color || accent; g.textAlign = x > pr.x + pr.w - 90 ? 'right' : 'left'; g.fillText(m.label, x + (g.textAlign === 'right' ? -4 : 4), r.y + r.h - 9 - 13 * (m.row || 0)); } });  // 범례(위쪽)와 겹치지 않게 아래쪽에 적는다
    }
