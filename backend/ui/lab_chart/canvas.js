    function LabChart(el) {
        this.el = el;
        el.style.position = 'relative';
        this.canvas = document.createElement('canvas');
        this.canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block;cursor:crosshair';
        el.appendChild(this.canvas);
        this.spec = { xMode: 'date', panes: [], marks: [] };
        this.xs = []; this.view = [0, 1]; this.hover = null; this.onHover = null; this.rects = []; this.sides = { l: 1, r: 0 }; this.numRange = [0, 1];  // sides: 쪽마다 쓰는 축 수
        const c = this.canvas;
        c.addEventListener('wheel', (ev) => {
            if (!this.count()) return;
            ev.preventDefault();
            const r = this.plotRect(), at = this.view[0] + (ev.clientX - c.getBoundingClientRect().left - r.x) / r.w * (this.view[1] - this.view[0]);
            const span = this.view[1] - this.view[0], full = this.full(), next = Math.max(this.minSpan(), Math.min(full[1] - full[0], span * (ev.deltaY < 0 ? 1 / 1.25 : 1.25))), k = (at - this.view[0]) / span;
            this.setView(at - k * next, at - k * next + next);
        }, { passive: false });
        c.addEventListener('mousedown', (ev) => { if (ev.button === 0) { this.drag = { x: ev.clientX, view: this.view.slice() }; c.style.cursor = 'grabbing'; ev.preventDefault(); } });
        c.addEventListener('mousemove', (ev) => {
            const box = c.getBoundingClientRect(), r = this.plotRect();
            if (this.drag) { if (!(ev.buttons & 1)) this.endDrag(); else { const dx = (ev.clientX - this.drag.x) / r.w * (this.drag.view[1] - this.drag.view[0]); this.setView(this.drag.view[0] - dx, this.drag.view[1] - dx); } }
            this.hover = { x: ev.clientX - box.left, y: ev.clientY - box.top };
            this.draw();
            if (this.onHover) this.onHover(this.drag ? null : this.hoverInfo(), ev);
        });
        c.addEventListener('mouseup', () => this.endDrag());
        c.addEventListener('mouseleave', () => { this.endDrag(); this.hover = null; this.draw(); if (this.onHover) this.onHover(null); });
        c.addEventListener('dblclick', () => this.fit());
        new ResizeObserver(() => this.draw()).observe(el);
    }
