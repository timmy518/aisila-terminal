    const P = LabChart.prototype;
    P.endDrag = function () { this.drag = null; this.canvas.style.cursor = 'crosshair'; };
    P.count = function () { return this.spec.panes.reduce((n, p) => n + p.series.length, 0); };
    // 바깥 축(쪽의 2번째부터) 한 줄의 폭: 축이 많아 축 칸이 차트 너비의 절반을 넘으면 줄여서(34px까지) 그림 칸을 지킨다
    P.axisW2 = function () {
        const extra = Math.max(0, this.sides.l - 1) + Math.max(0, this.sides.r - 1);
        if (!extra) return AXIS_W2;
        const firsts = (this.sides.l ? AXIS_W : 8) + (this.sides.r ? AXIS_W : 8), room = this.el.clientWidth * 0.5 - firsts;
        return Math.max(AXIS_W2_MIN, Math.min(AXIS_W2, Math.floor(room / extra)));
    };
    P.slotOffset = function (k) { return k <= 1 ? 0 : AXIS_W + (k - 2) * this.axisW2(); };  // 그 쪽의 k번째 축이 그림에서 떨어진 거리
    P.plotRect = function () {
        const w = this.el.clientWidth, room = (n) => (n ? this.slotOffset(n) + (n > 1 ? this.axisW2() : AXIS_W) : 8), left = room(this.sides.l), right = room(this.sides.r);
        return { x: left, w: Math.max(10, w - left - right) };
    };
    P.full = function () { return this.spec.xMode === 'date' ? [-0.5, Math.max(0.5, this.xs.length - 0.5)] : this.numRange; };
    P.minSpan = function () { return this.spec.xMode === 'date' ? Math.min(8, this.xs.length) : (this.numRange[1] - this.numRange[0]) / 200; };
    P.setView = function (a, b) {
        const full = this.full(), span = Math.min(b - a, full[1] - full[0]);
        if (a < full[0]) a = full[0]; if (a + span > full[1]) a = full[1] - span;
        this.view = [a, a + span];
        this.draw();
    };
    P.fit = function () { this.view = this.full().slice(); this.draw(); };
    // 보이는 구간을 날짜(또는 숫자)로 돌려준다 / 정한다
    P.range = function () { if (this.spec.xMode !== 'date') return this.view.slice(); const n = this.xs.length; return n ? [this.xs[Math.max(0, Math.min(n - 1, Math.ceil(this.view[0])))], this.xs[Math.max(0, Math.min(n - 1, Math.floor(this.view[1])))]] : null; };
    P.setRange = function (from, to) { if (this.spec.xMode !== 'date') return this.setView(from, to); if (!this.xs.length) return; this.setView(lowerBound(this.xs, from) - 0.5, Math.max(lowerBound(this.xs, from) + 1, lowerBound(this.xs, to + 1)) - 0.5); };

