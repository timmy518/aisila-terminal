    P.draw = function () {
        const c = this.canvas, w = this.el.clientWidth, h = this.el.clientHeight, dpr = window.devicePixelRatio || 1;
        if (w < 40 || h < 40) return;
        if (c.width !== Math.round(w * dpr) || c.height !== Math.round(h * dpr)) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
        const g = c.getContext('2d');
        g.setTransform(dpr, 0, 0, dpr, 0, 0);
        g.clearRect(0, 0, w, h);
        g.font = FONT; g.textBaseline = 'middle';
        const dim = css('--text-dim', '#888'), line = '#222', bright = css('--text-bright', '#ddd'), accent = css('--text-accent', '#ffb000');
        if (!this.count()) { g.fillStyle = dim; g.textAlign = 'center'; g.fillText('왼쪽에서 자료를 추가하면 여기에 그려집니다', w / 2, h / 2); return; }
        const pr = this.plotRect(), rects = this.layout(), [v0, v1] = this.view, xAt = (p) => pr.x + (p - v0) / (v1 - v0) * pr.w, unit = pr.w / (v1 - v0);
        this.rects = rects.map((r, i) => ({ ...r, pane: this.spec.panes[i] }));
        // 가로 눈금
        const ticks = this.xTicks(pr.w);
        g.textAlign = 'center'; g.fillStyle = dim;
        ticks.forEach((t) => { const x = xAt(t.pos); if (x >= pr.x - 1 && x <= pr.x + pr.w + 1) g.fillText(t.label, x, h - PAD.bottom / 2); });
        this.spec.panes.forEach((pane, n) => {
            const r = rects[n], axes = pane._axes && pane._axes.length ? pane._axes : ['l'];
            const {ranges, ys} = labPaneScale(this, pane, axes, r);
            paintLabGrid(this, g, pane, {pr, r, axes, ranges, ys, ticks, xAt, dim, line, accent});
            g.save(); g.beginPath(); g.rect(pr.x, r.y, pr.w, r.h); g.clip();
            paintLabSeries(g, pane, r, ranges, ys, xAt, unit, v0, v1);
            paintLabMarks(this, g, n, pr, r, xAt, accent);
            g.restore();
            paintLabLegend(g, pane, pr, r);
        });
        paintLabCursor(this, g, {pr, rects, v0, v1, xAt, h, bright});
    };
