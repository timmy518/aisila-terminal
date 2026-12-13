    // 마우스가 가리키는 자리의 값들 (풍선에 쓴다)
    P.hoverInfo = function () {
        if (!this.hover || !this.count()) return null;
        const pr = this.plotRect(); if (this.hover.x < pr.x || this.hover.x > pr.x + pr.w) return null;
        const p = this.snap(this.view[0] + (this.hover.x - pr.x) / pr.w * (this.view[1] - this.view[0])), rows = [];
        this.spec.panes.forEach((pane) => pane.series.forEach((s) => {
            let k = lowerBound(s._pos, p + 1e-9) - 1;  // 그 자리 또는 바로 앞의 값
            if (this.spec.xMode !== 'date' && k + 1 < s._pos.length && (k < 0 || Math.abs(s._pos[k + 1] - p) < Math.abs(s._pos[k] - p))) k++;
            if (k < 0) return;
            const i = s._idx[k], q = pane._ranges && pane._ranges[axisOf(s)], span = q ? q.hi - q.lo : null;
            rows.push({ name: s.name, color: s.color, text: s.type === 'candle' && s.o ? `시 ${fmt(s.o[i], span)} 고 ${fmt(s.h[i], span)} 저 ${fmt(s.l[i], span)} 종 ${fmt(s.y[i], span)}` : fmt(s.y[i], span), value: s.y[i] });
        }));
        return { label: this.xLabel(p), rows };
    };
