// 랩 탭의 차트: 여러 칸(위아래)에 자료를 겹쳐 그린다. 캔버스에 직접 그리며 다른 라이브러리를 쓰지 않는다.
//
//   const chart = new LabChart(상자 요소);
//   chart.set({ xMode: 'date' | 'number', xUnit: '개월', panes: [{ log: { l: false, r: false }, weight: 2, series: [
//       { name, color, type: 'line' | 'area' | 'step' | 'bar' | 'candle' | 'dots', axis: 'l' | 'r' | 'l2' | 'r2' | 'l3' … (몇 개든), width, x: [...], y: [...], o, h, l } ] }], marks: [{ x, label, color }] });
//   축: 한 칸에 왼쪽·오른쪽 몇 개든 (10-28 사용자 "하나의 창에서 다수의 지표를 겹쳐서" · "사용자 의향에 따라 더늘어나게") — 2번째부터는 바깥쪽으로 한 줄씩 더 붙고(많으면 줄 폭을 34px까지 줄임), 눈금 글자는 그 축 자료의 색.
//   log 는 { l, r, l2, … } — 없는 축은 같은 쪽 첫 축(l·r)의 설정을 따른다.
//   chart.fit();                      // 전체가 보이게
//   chart.onHover = (정보, 마우스 이벤트) => {};   // 정보: { label, rows: [{ name, color, text }] } 또는 null
//
// 가로축: 'date'는 날짜 수(1970-01-01부터)이고, 자료가 있는 날만 차례로 늘어놓는다(주말·휴일 빈칸 없음). 'number'는 숫자 그대로(경과 기간 등).
// 조작: 마우스 휠로 가로 확대·축소, 끌어서 이동, 두 번 누르면 전체 보기. 세로축은 보이는 구간에 맞춰진다.
(function (root) {
    'use strict';
    const PAD = { top: 4, bottom: 20, gap: 6 }, AXIS_W = 58, AXIS_W2 = 50, AXIS_W2_MIN = 34, FONT = '11px "D2Coding", "Consolas", monospace';
    // 축 이름: 'l'·'r'(쪽의 1번째), 'l2'·'r2'…(몇 번째든 — 10-28 사용자 "그거 사용자 의향에 따라 더늘어나게": 쪽마다 4개 상한을 없앴다)
    const axisOf = (s) => { const a = String(s.axis || 'l'); return /^[lr]\d*$/.test(a) ? (a.slice(1) === '1' ? a[0] : a) : 'l'; };
    const sideOf = (a) => a[0], slotOf = (a) => Number(a.slice(1) || 1);
    const axisName = (a) => (sideOf(a) === 'r' ? '오른쪽' : '왼쪽') + (slotOf(a) > 1 ? ' ' + slotOf(a) : '');
    const byAxis = (a, b) => slotOf(a) - slotOf(b) || (sideOf(a) === sideOf(b) ? 0 : sideOf(a) === 'l' ? -1 : 1);
    const css = (name, fallback) => (getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback);
    const finite = (v) => typeof v === 'number' && isFinite(v);
    const dayText = (d) => new Date(d * 86400000).toISOString().slice(0, 10);
    function fmt(v, span) {  // 축과 풍선에 쓰는 숫자 표기
        if (!finite(v)) return '–';
        const a = Math.abs(v);
        if (a >= 1e12) return (v / 1e12).toFixed(2) + 'T'; if (a >= 1e9) return (v / 1e9).toFixed(2) + 'B'; if (a >= 1e6) return (v / 1e6).toFixed(2) + 'M';
        const s = span == null ? a : Math.abs(span), digits = s >= 1000 ? 0 : s >= 20 ? 1 : s >= 1 ? 2 : s >= 0.05 ? 3 : 4;
        return v.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
    }
    function niceTicks(lo, hi, count) {
        const raw = (hi - lo) / Math.max(1, count), mag = Math.pow(10, Math.floor(Math.log10(raw))), n = raw / mag, step = (n < 1.5 ? 1 : n < 3 ? 2 : n < 7 ? 5 : 10) * mag, out = [];
        for (let v = Math.ceil(lo / step) * step; v <= hi + step * 1e-9; v += step) out.push(Math.abs(v) < step * 1e-9 ? 0 : v);
        return out;
    }
    function logTicks(lo, hi) {
        const out = [];
        for (let e = Math.floor(Math.log10(lo)); e <= Math.ceil(Math.log10(hi)); e++) for (const m of [1, 2, 5]) { const v = m * Math.pow(10, e); if (v >= lo && v <= hi) out.push(v); }
        return out.length >= 3 ? out : niceTicks(lo, hi, 5).filter((v) => v > 0);  // 범위가 좁으면(10배가 안 되면) 보통 눈금을 로그 위치에 찍는다
    }
    const lowerBound = (arr, v) => { let lo = 0, hi = arr.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (arr[mid] < v) lo = mid + 1; else hi = mid; } return lo; };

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

    P.set = function (spec, keepView) {
        const full = this.full(), zoomed = Math.abs(this.view[0] - full[0]) > 1e-9 || Math.abs(this.view[1] - full[1]) > 1e-9;  // 전체를 보고 있었으면 새 자료가 와도 전체를 보여 준다
        const before = keepView && zoomed && this.xs.length ? this.range() : null, mode = this.spec.xMode;
        this.spec = { xMode: spec.xMode || 'date', xUnit: spec.xUnit || '', panes: spec.panes || [], marks: spec.marks || [] };
        this.sides = { l: 0, r: 0 };
        const all = new Set(); let lo = Infinity, hi = -Infinity;
        this.spec.panes.forEach((p) => {
            const used = [...new Set(p.series.map(axisOf))];
            ['l', 'r'].forEach((side) => { const mine = used.filter((a) => sideOf(a) === side).sort((a, b) => slotOf(a) - slotOf(b)); this.sides[side] = Math.max(this.sides[side], mine.length); });
            p._axes = used.slice().sort(byAxis);
            // 쪽마다 쓰는 축을 안쪽부터 차례로 앉힌다 (l·l3 만 쓰면 l3 도 두 번째 줄에) — 축 이름(l3)과 그림 자리(2번째 줄)를 따로 둔다
            p._slot = {}; ['l', 'r'].forEach((side) => p._axes.filter((a) => sideOf(a) === side).sort((a, b) => slotOf(a) - slotOf(b)).forEach((a, k) => { p._slot[a] = k + 1; }));
            p.series.forEach((s) => { s.x.forEach((x, i) => { if (finite(s.y[i])) { all.add(x); if (x < lo) lo = x; if (x > hi) hi = x; } }); });
        });
        if (!this.sides.l && !this.sides.r) this.sides.l = 1;
        this.xs = Array.from(all).sort((a, b) => a - b);
        this.numRange = !finite(lo) ? [0, 1] : lo < hi ? [lo - (hi - lo) * 0.02, hi + (hi - lo) * 0.02] : [lo - 1, hi + 1];
        // 자료마다 가로 위치를 미리 구해 둔다 (날짜 축이면 '몇 번째 날인지'). _gap은 이웃한 값 사이의 보통 간격: 막대·봉의 너비에 쓴다
        this.spec.panes.forEach((p) => p.series.forEach((s) => {
            const pos = [], idx = []; s.x.forEach((x, i) => { if (finite(s.y[i])) { pos.push(this.spec.xMode === 'date' ? lowerBound(this.xs, x) : x); idx.push(i); } });
            const gaps = []; for (let k = 1; k < pos.length; k++) gaps.push(pos[k] - pos[k - 1]);
            gaps.sort((a, b) => a - b);
            s._pos = pos; s._idx = idx; s._gap = gaps.length ? gaps[gaps.length >> 1] || 1 : 1;
        }));
        if (before && mode === this.spec.xMode && this.xs.length) this.setRange(before[0], before[1]); else this.fit();
    };

    P.layout = function () {
        const h = this.el.clientHeight, panes = this.spec.panes, total = panes.reduce((t, p) => t + (p.weight || 1), 0) || 1, usable = h - PAD.top - PAD.bottom - PAD.gap * Math.max(0, panes.length - 1);
        let y = PAD.top;
        return panes.map((p) => { const ph = Math.max(20, usable * (p.weight || 1) / total), r = { y, h: ph }; y += ph + PAD.gap; return r; });
    };
    // 한 칸의 한 축에 대해, 보이는 구간의 값 범위를 구한다
    P.yRange = function (pane, axis) {
        let lo = Infinity, hi = -Infinity; const log = pane.log && (axis in pane.log ? pane.log[axis] : pane.log[sideOf(axis)]), [v0, v1] = this.view;
        pane.series.forEach((s) => {
            if (axisOf(s) !== axis) return;
            const a = lowerBound(s._pos, v0), b = lowerBound(s._pos, v1 + 1e-9);
            for (let k = Math.max(0, a - 1); k < Math.min(s._pos.length, b + 1); k++) {
                if (s._pos[k] < v0 - 1e-9 || s._pos[k] > v1 + 1e-9) continue;
                const i = s._idx[k], top = s.type === 'candle' && s.h ? s.h[i] : s.y[i], bottom = s.type === 'candle' && s.l ? s.l[i] : s.y[i];
                if (log && !(bottom > 0)) continue;
                if (top > hi) hi = top; if (bottom < lo) lo = bottom;
            }
            if (s.type === 'bar' && !log) { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
        });
        if (lo === Infinity) return null;
        if (log) { const a = Math.log10(lo), b = Math.log10(hi), pad = (b - a) * 0.06 || 0.05; return { lo: Math.pow(10, a - pad), hi: Math.pow(10, b + pad), log: true }; }
        const pad = (hi - lo) * 0.07 || Math.abs(hi) * 0.02 || 1;
        return { lo: lo === 0 ? 0 : lo - pad, hi: hi === 0 ? 0 : hi + pad, log: false };
    };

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
            const r = rects[n], axes = pane._axes && pane._axes.length ? pane._axes : ['l'], ranges = {}, ys = {};
            axes.forEach((a) => { ranges[a] = this.yRange(pane, a); });
            const yOf = (a) => { const q = ranges[a]; if (!q) return () => NaN; return q.log ? (v) => (v > 0 ? r.y + r.h - (Math.log10(v) - Math.log10(q.lo)) / (Math.log10(q.hi) - Math.log10(q.lo)) * r.h : NaN) : (v) => r.y + r.h - (v - q.lo) / (q.hi - q.lo) * r.h; };
            axes.forEach((a) => { ys[a] = yOf(a); });
            pane._ranges = ranges; pane._ys = ys;
            g.strokeStyle = '#2c2c2c'; g.lineWidth = 1; g.strokeRect(pr.x + 0.5, r.y + 0.5, pr.w - 1, r.h - 1);
            // 세로 눈금: 축마다 한 줄 (같은 쪽 2번째 축부터는 바깥으로). 가로 눈금선은 첫 축 것만.
            // 축이 둘 이상이면 눈금 글자를 그 축 자료의 색으로 (축에 자료가 여럿이면 첫 자료 색) — 어느 축이 어느 자료 것인지 바로 보이게
            const many = axes.length > 1, gridAxis = axes.find((a) => ranges[a]);
            axes.forEach((a) => {
                const q = ranges[a]; if (!q) return;
                const list = q.log ? logTicks(q.lo, q.hi) : niceTicks(q.lo, q.hi, Math.max(2, Math.floor(r.h / 44)));
                const side = sideOf(a), off = this.slotOffset((pane._slot && pane._slot[a]) || 1), tx = side === 'l' ? pr.x - 5 - off : pr.x + pr.w + 5 + off;
                const owner = pane.series.find((s) => axisOf(s) === a), col = many && owner ? owner.color : dim;
                g.textAlign = side === 'l' ? 'right' : 'left'; g.fillStyle = col;
                if (off) { g.strokeStyle = col; g.globalAlpha = 0.5; const ex = side === 'l' ? pr.x - off - 1 : pr.x + pr.w + off + 1; g.beginPath(); g.moveTo(Math.round(ex) + 0.5, r.y); g.lineTo(Math.round(ex) + 0.5, r.y + r.h); g.stroke(); g.globalAlpha = 1; }  // 바깥 축의 경계선
                list.forEach((v) => { const y = ys[a](v); if (y < r.y + 5 || y > r.y + r.h - 5) return; if (a === gridAxis) { g.strokeStyle = line; g.beginPath(); g.moveTo(pr.x, Math.round(y) + 0.5); g.lineTo(pr.x + pr.w, Math.round(y) + 0.5); g.stroke(); } g.fillStyle = col; g.fillText(fmt(v, q.hi - q.lo), tx, y); });
                if (q.log) { g.fillStyle = accent; g.fillText('로그', tx, r.y + 8); }
            });
            ticks.forEach((t) => { const x = Math.round(xAt(t.pos)) + 0.5; if (x > pr.x && x < pr.x + pr.w) { g.strokeStyle = '#191919'; g.beginPath(); g.moveTo(x, r.y); g.lineTo(x, r.y + r.h); g.stroke(); } });
            g.save(); g.beginPath(); g.rect(pr.x, r.y, pr.w, r.h); g.clip();
            const bars = pane.series.filter((s) => s.type === 'bar');
            pane.series.forEach((s) => {
                const y = ys[axisOf(s)], a = Math.max(0, lowerBound(s._pos, v0) - 1), b = Math.min(s._pos.length, lowerBound(s._pos, v1) + 2);
                g.strokeStyle = g.fillStyle = s.color; g.lineWidth = s.width || 1.5;
                const bw = Math.max(1, unit * s._gap * 0.72);
                if (s.type === 'candle' && s.o && s.h && s.l) {
                    const up = css('--text-up', '#22dd66'), down = css('--text-down', '#ff4444');
                    for (let k = a; k < b; k++) { const i = s._idx[k], x = xAt(s._pos[k]), col = s.y[i] >= s.o[i] ? up : down; g.strokeStyle = g.fillStyle = col; g.lineWidth = 1;
                        g.beginPath(); g.moveTo(Math.round(x) + 0.5, y(s.h[i])); g.lineTo(Math.round(x) + 0.5, y(s.l[i])); g.stroke();
                        if (bw >= 3) { const top = y(Math.max(s.o[i], s.y[i])), bot = y(Math.min(s.o[i], s.y[i])); g.fillRect(Math.round(x - bw / 2), top, Math.max(1, Math.round(bw)), Math.max(1, bot - top)); } }
                } else if (s.type === 'bar') {
                    const q = ranges[axisOf(s)], base = y(q.log ? q.lo : Math.max(q.lo, Math.min(0, q.hi))), each = bw / bars.length, off = bars.indexOf(s) * each - bw / 2;
                    for (let k = a; k < b; k++) { const yy = y(s.y[s._idx[k]]); if (finite(yy)) g.fillRect(xAt(s._pos[k]) + off, Math.min(yy, base), Math.max(1, each - (each > 3 ? 1 : 0)), Math.max(1, Math.abs(base - yy))); }
                } else if (s.type === 'dots') {
                    for (let k = a; k < b; k++) { const yy = y(s.y[s._idx[k]]); if (finite(yy)) { g.beginPath(); g.arc(xAt(s._pos[k]), yy, 2.2, 0, 6.2832); g.fill(); } }
                } else {
                    g.beginPath(); let pen = false, firstX = 0, lastX = 0, prevY = 0;
                    for (let k = a; k < b; k++) { const x = xAt(s._pos[k]), yy = y(s.y[s._idx[k]]); if (!finite(yy)) continue; if (!pen) { g.moveTo(x, yy); firstX = x; pen = true; } else { if (s.type === 'step') g.lineTo(x, prevY); g.lineTo(x, yy); } lastX = x; prevY = yy; }
                    g.stroke();
                    if (s.type === 'area' && pen) { g.lineTo(lastX, r.y + r.h); g.lineTo(firstX, r.y + r.h); g.closePath(); g.globalAlpha = 0.14; g.fill(); g.globalAlpha = 1; }
                }
            });
            // 표시선 (기준일, 사건 날짜 등)
            this.spec.marks.forEach((m) => { const p = this.spec.xMode === 'date' ? lowerBound(this.xs, m.x) : m.x, x = Math.round(xAt(p)) + 0.5; g.strokeStyle = m.color || accent; g.setLineDash([3, 3]); g.lineWidth = 1; g.beginPath(); g.moveTo(x, r.y); g.lineTo(x, r.y + r.h); g.stroke(); g.setLineDash([]);
                if (n === 0 && m.label) { g.fillStyle = m.color || accent; g.textAlign = x > pr.x + pr.w - 90 ? 'right' : 'left'; g.fillText(m.label, x + (g.textAlign === 'right' ? -4 : 4), r.y + r.h - 9 - 13 * (m.row || 0)); } });  // 범례(위쪽)와 겹치지 않게 아래쪽에 적는다
            g.restore();
            // 범례: 칸 왼쪽 위에 이름을 색으로 적는다
            let lx = pr.x + 6, ly = r.y + 10; g.textAlign = 'left';
            pane.series.forEach((s) => { const text = s.name + (axisOf(s) !== 'l' ? ` (${axisName(axisOf(s))})` : ''), tw = g.measureText(text).width; if (lx + tw > pr.x + pr.w - 6 && lx > pr.x + 6) { lx = pr.x + 6; ly += 14; } g.fillStyle = s.color; g.fillText(text, lx, ly); lx += tw + 14; });
        });
        // 십자선
        if (this.hover && !this.drag && this.hover.x >= pr.x && this.hover.x <= pr.x + pr.w) {
            const p = this.snap(v0 + (this.hover.x - pr.x) / pr.w * (v1 - v0)), x = Math.round(xAt(p)) + 0.5;
            g.strokeStyle = '#666'; g.lineWidth = 1; g.setLineDash([2, 3]);
            g.beginPath(); g.moveTo(x, PAD.top); g.lineTo(x, h - PAD.bottom); g.stroke();
            const r = rects.find((q) => this.hover.y >= q.y && this.hover.y <= q.y + q.h);
            if (r) { g.beginPath(); g.moveTo(pr.x, Math.round(this.hover.y) + 0.5); g.lineTo(pr.x + pr.w, Math.round(this.hover.y) + 0.5); g.stroke(); }
            g.setLineDash([]);
            const label = this.xLabel(p), tw = g.measureText(label).width + 10, bx = Math.max(pr.x, Math.min(pr.x + pr.w - tw, x - tw / 2));
            g.fillStyle = bright; g.fillRect(bx, h - PAD.bottom + 1, tw, PAD.bottom - 2); g.fillStyle = '#000'; g.textAlign = 'center'; g.fillText(label, bx + tw / 2, h - PAD.bottom / 2);
        }
    };
    P.snap = function (p) { return this.spec.xMode === 'date' ? Math.max(0, Math.min(this.xs.length - 1, Math.round(p))) : p; };
    P.xLabel = function (p) { return this.spec.xMode === 'date' ? dayText(this.xs[Math.round(p)]) : `${(+p.toFixed(2)).toLocaleString('en-US')}${this.spec.xUnit || ''}`; };
    P.xTicks = function (width) {
        const [v0, v1] = this.view, room = Math.max(2, Math.floor(width / 78));
        if (this.spec.xMode !== 'date') return niceTicks(v0, v1, room).map((v) => ({ pos: v, label: `${+v.toFixed(6)}${this.spec.xUnit || ''}` }));
        const a = Math.max(0, Math.ceil(v0)), b = Math.min(this.xs.length - 1, Math.floor(v1)), out = [];
        if (b < a) return out;
        const ym = (d) => { const x = new Date(d * 86400000); return [x.getUTCFullYear(), x.getUTCMonth()]; }, [y0, m0] = ym(this.xs[a]), [y1, m1] = ym(this.xs[b]), months = (y1 - y0) * 12 + (m1 - m0) + 1;
        const sparse = b > a && (this.xs[b] - this.xs[a]) / (b - a) >= 25, name = (d) => (sparse ? dayText(d).slice(0, 7) : dayText(d).slice(5));  // 월별·분기별 자료는 연-월로 적는다
        if (b - a + 1 <= room) { for (let i = a; i <= b; i++) out.push({ pos: i, label: name(this.xs[i]) }); return out; }
        if (months <= 2) { const step = Math.ceil((b - a + 1) / room); for (let i = a; i <= b; i += step) out.push({ pos: i, label: name(this.xs[i]) }); return out; }
        const mStep = [1, 2, 3, 6].find((s) => months / s <= room), yStep = mStep ? 0 : [1, 2, 5, 10, 20, 50].find((s) => (y1 - y0 + 1) / s <= room) || 100;
        let prev = a > 0 ? ym(this.xs[a - 1]) : null;
        for (let i = a; i <= b; i++) { const cur = ym(this.xs[i]);  // 달(또는 해)이 바뀌는 첫 칸에 눈금을 둔다
            if (prev && (cur[0] !== prev[0] || cur[1] !== prev[1])) { if (mStep) { if (cur[1] % mStep === 0) out.push({ pos: i, label: cur[1] === 0 ? String(cur[0]) : `${cur[1] + 1}월` }); } else if (cur[0] !== prev[0] && cur[0] % yStep === 0) out.push({ pos: i, label: String(cur[0]) }); }
            prev = cur; }
        return out;
    };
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
    LabChart.fmt = fmt;
    LabChart.axisName = axisName; LabChart.axisOf = axisOf;
    root.LabChart = LabChart;
})(window);
