    function paintLabLegend(g, pane, pr, r) {
        // 범례: 칸 왼쪽 위에 이름을 색으로 적는다
        let lx = pr.x + 6, ly = r.y + 10; g.textAlign = 'left';
        pane.series.forEach((s) => { const text = s.name + (axisOf(s) !== 'l' ? ` (${axisName(axisOf(s))})` : ''), tw = g.measureText(text).width; if (lx + tw > pr.x + pr.w - 6 && lx > pr.x + 6) { lx = pr.x + 6; ly += 14; } g.fillStyle = s.color; g.fillText(text, lx, ly); lx += tw + 14; });
    }
