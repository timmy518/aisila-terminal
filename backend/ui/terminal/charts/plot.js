
    // ---------------------------------------------------------------- 그림·종목 검색·옵션 계산 (리서치 탭과 파생 탭의 옵션 보기가 같이 쓴다)

    // 선·막대 그림. x는 순서대로 같은 간격으로 놓는다(행사가, 만기, 시각 등).
    // o = { xs, series: [{ ys, type: 'line' | 'bar', color, axis: 'r'(오른쪽 축), dash, name, width, dots }], xFmt, yFmt, y2Fmt, marks: [{ x, label, color }], zero,
    //       minStep(x 한 칸의 최소 너비. 칸이 많아 다 안 들어가면 옆으로 스크롤된다), focus(처음에 가운데로 오게 할 x 값), axisColor: { l, r }(축 숫자 색) }
    //       zoom(확대 상태를 기억할 이름. 주면 처음에는 전체가 한 화면에 들어오고, 마우스 휠로 가로 확대·축소, 끌어서 좌우 이동, 두 번 누르면 처음으로)
    const PLOT_ZOOM = new Map();  // zoom 이름 -> { sig(어떤 자료의 확대 상태인지), z(배율, 1 = 전체), left(옆으로 넘긴 위치) }
    function plot(el, o) {
        el._plot = o;
        const W0 = el.clientWidth, H = el.clientHeight, n = o.xs.length;
        if (W0 < 80 || H < 60 || !n) { el.innerHTML = n ? '' : '<div class="empty">표시할 자료가 없습니다</div>'; return; }
        const right = o.series.some((s) => s.axis === 'r'), padL = 48, padR = right ? 50 : 10, padT = 14, padB = 18;
        const sig = `${n}|${o.xs[0]}|${o.xs[n - 1]}`;
        let zs = o.zoom ? PLOT_ZOOM.get(o.zoom) : null;
        if (o.zoom && (!zs || zs.sig !== sig)) PLOT_ZOOM.set(o.zoom, zs = { sig, z: 1, left: 0 });  // 범위나 만기를 바꾸면 처음(전체)부터
        const W = Math.max(W0, Math.ceil(padL + padR + n * (o.minStep || 0)), zs ? Math.round(padL + padR + (W0 - padL - padR) * zs.z) : 0), wide = W > W0, w = W - padL - padR, h = H - padT - padB;
        const step = w / n;
        // 확대해서 일부만 보일 때는 세로축을 지금 보이는 구간의 값에 맞춘다 (끝쪽 행사가를 확대하면 작은 값도 크게 보이게)
        const seen = zs && wide ? [Math.max(0, Math.min(n - 1, Math.floor(zs.left / step))), Math.max(0, Math.min(n - 1, Math.ceil((zs.left + W0 - padL - padR) / step) - 1))] : [0, n - 1];
        const span = (axis, from, to) => {
            let lo = Infinity, hi = -Infinity;
            o.series.forEach((s) => { if ((s.axis || 'l') === axis) for (let i = from; i <= to; i++) { const v = s.ys[i]; if (v != null && isFinite(v)) { if (v < lo) lo = v; if (v > hi) hi = v; } } });
            if (lo === Infinity) return from > 0 || to < n - 1 ? span(axis, 0, n - 1) : null;  // 보이는 구간에 값이 없으면 전체 기준
            if (o.zero && axis === 'l') { lo = Math.min(lo, 0); hi = Math.max(hi, 0); }
            if (hi === lo) { hi += Math.abs(hi) * 0.01 || 1; lo -= Math.abs(lo) * 0.01 || 1; }
            const pad = (hi - lo) * 0.06;
            return [o.zero && axis === 'l' && lo === 0 ? 0 : lo - pad, o.zero && axis === 'l' && hi === 0 ? 0 : hi + pad];
        };
        const ranges = { l: span('l', seen[0], seen[1]), r: span('r', seen[0], seen[1]) };
        const xAt = (i) => padL + step * (i + 0.5), yAt = (v, axis) => padT + h - (v - ranges[axis][0]) / (ranges[axis][1] - ranges[axis][0]) * h;
        const xOf = (value) => {  // 값이 xs 사이에 있을 때의 위치 (현재가 표시용)
            if (value <= o.xs[0]) return xAt(0);
            if (value >= o.xs[n - 1]) return xAt(n - 1);
            let i = 0;
            while (i < n - 2 && o.xs[i + 1] < value) i++;
            return xAt(i + (value - o.xs[i]) / (o.xs[i + 1] - o.xs[i]));
        };
        const yFmt = o.yFmt || ((v) => v.toLocaleString('en-US', { maximumFractionDigits: 2 })), y2Fmt = o.y2Fmt || yFmt, xFmt = o.xFmt || String;
        let svg = '', axis = '';
        const tint = (side) => o.axisColor && o.axisColor[side] ? ` style="fill:${o.axisColor[side]}"` : '';
        if (ranges.l) for (let k = 0; k <= 4; k++) {
            const v = ranges.l[0] + (ranges.l[1] - ranges.l[0]) * k / 4, y = yAt(v, 'l'), label = `<text x="${padL - 5}" y="${y + 3}" text-anchor="end"${tint('l')}>${yFmt(v)}</text>`;
            svg += `<line x1="${padL}" x2="${W - padR}" y1="${y}" y2="${y}" stroke="#222"/>${label}`;
            axis += label;
            if (ranges.r) svg += `<text x="${W - padR + 5}" y="${y + 3}"${tint('r')}>${y2Fmt(ranges.r[0] + (ranges.r[1] - ranges.r[0]) * k / 4)}</text>`;
        }
        if (ranges.l && ranges.l[0] < 0 && ranges.l[1] > 0) svg += `<line x1="${padL}" x2="${W - padR}" y1="${yAt(0, 'l')}" y2="${yAt(0, 'l')}" stroke="#555"/>`;
        const every = Math.max(1, Math.ceil(n / Math.max(2, Math.floor(w / 62))));
        for (let i = 0; i < n; i += every) svg += `<text x="${xAt(i)}" y="${H - 5}" text-anchor="middle">${xFmt(o.xs[i])}</text>`;
        const bars = o.series.filter((s) => s.type === 'bar'), bw = Math.max(1, step * 0.82 / Math.max(1, bars.length));
        bars.forEach((s, b) => {
            const axis = s.axis || 'l';
            if (!ranges[axis]) return;
            const base = yAt(Math.max(ranges[axis][0], Math.min(0, ranges[axis][1])), axis);
            s.ys.forEach((v, i) => {
                if (v == null || !isFinite(v) || v === 0) return;
                const y = yAt(v, axis), x = xAt(i) - bw * bars.length / 2 + bw * b;
                svg += `<rect x="${x.toFixed(1)}" y="${Math.min(y, base).toFixed(1)}" width="${Math.max(1, bw - (bw > 3 ? 1 : 0)).toFixed(1)}" height="${Math.max(0.5, Math.abs(base - y)).toFixed(1)}" fill="${typeof s.color === 'function' ? s.color(v) : s.color}"${s.opacity ? ` fill-opacity="${s.opacity}"` : ''}/>`;
            });
        });
        o.series.filter((s) => s.type !== 'bar').forEach((s) => {
            const axis = s.axis || 'l';
            let path = '', pen = false, dots = '';
            s.ys.forEach((v, i) => {
                if (v == null || !isFinite(v)) { pen = false; return; }
                path += `${pen ? 'L' : 'M'}${xAt(i).toFixed(1)},${yAt(v, axis).toFixed(1)}`;
                if (s.dots) dots += `<circle cx="${xAt(i).toFixed(1)}" cy="${yAt(v, axis).toFixed(1)}" r="2.5" fill="${s.color}"/>`;
                pen = true;
            });
            svg += dots;
            svg += `<path d="${path}" fill="none" stroke="${s.color}" stroke-width="${s.width || 1.5}"${s.dash ? ' stroke-dasharray="4 3"' : ''}/>`;
        });
        (o.marks || []).forEach((m) => {
            if (m.x == null || !isFinite(m.x)) return;
            const x = xOf(m.x);
            svg += `<line x1="${x}" x2="${x}" y1="${padT}" y2="${padT + h}" stroke="${m.color || '#888'}" stroke-dasharray="3 3"/><text x="${x}" y="${padT - 4}" text-anchor="middle" style="fill:${m.color || '#aaa'}">${esc(m.label)}</text>`;
        });
        // 칸이 많아 그림이 칸보다 넓으면 옆으로 스크롤한다. 왼쪽 축 숫자는 넘겨도 제자리에 남게 따로 얹는다
        el.style.overflowX = wide ? 'auto' : ''; el.style.overflowY = wide ? 'hidden' : '';
        el.innerHTML = wide ? `<div style="position:relative;width:${W}px;height:${H}px"><svg width="${padL}" height="${H}" style="position:sticky;left:0;z-index:1;background:var(--bg-panel)">${axis}`
            + `<line x1="${padL - 0.5}" x2="${padL - 0.5}" y1="${padT}" y2="${padT + h}" stroke="#444"/></svg><svg width="${W}" height="${H}" style="position:absolute;left:0;top:0">${svg}</svg></div>` : `<svg width="${W}" height="${H}">${svg}</svg>`;
        el._geo = { padL, padR, step, n, W, W0 };
        el.style.cursor = zs && wide ? 'grab' : '';
        const focusKey = !zs && wide && o.focus != null && isFinite(o.focus) ? `${sig}|${o.focus}` : null;
        if (zs) el.scrollLeft = wide ? zs.left : 0;
        else if (focusKey && el._focus !== focusKey) el.scrollLeft = Math.max(0, xOf(o.focus) - W0 / 2);  // 같은 그림을 다시 그릴 때는 보던 자리를 그대로 둔다
        el._focus = focusKey;
        if (!el._bound) {
            el._bound = true;
            const zoomOf = () => el._plot && el._plot.zoom ? PLOT_ZOOM.get(el._plot.zoom) : null;
            el.addEventListener('wheel', (ev) => {
                const p = el._plot, g = el._geo, s = zoomOf();
                if (!p || !g || ev.shiftKey || Math.abs(ev.deltaY) <= Math.abs(ev.deltaX)) return;  // Shift+휠·가로 휠은 브라우저가 알아서 좌우로 넘긴다
                if (s) {  // 마우스가 가리키는 자리를 중심으로 가로 확대·축소. 한 칸이 70px이 될 때까지 키울 수 있다
                    ev.preventDefault();
                    const inner = g.W0 - g.padL - g.padR, z = Math.max(1, Math.min(Math.max(1, 70 * g.n / inner), s.z * (ev.deltaY < 0 ? 1.3 : 1 / 1.3)));
                    if (z === s.z) return;
                    const mx = ev.clientX - el.getBoundingClientRect().left, at = Math.max(0, Math.min(1, (mx + el.scrollLeft - g.padL) / (g.W - g.padL - g.padR)));
                    const wide = Math.max(g.W0, Math.round(g.padL + g.padR + inner * z));  // 확대한 뒤의 전체 너비. 가리키던 자리가 그대로 있도록 넘긴 위치를 먼저 정하고 그린다
                    s.z = z; s.left = Math.max(0, Math.min(wide - g.W0, g.padL + at * (wide - g.padL - g.padR) - mx));
                    plot(el, p);
                } else if (el.scrollWidth > el.clientWidth + 1) { el.scrollLeft += ev.deltaY; ev.preventDefault(); }  // 확대 기능이 없는 긴 그림은 휠로 좌우 이동
            }, { passive: false });
            el.addEventListener('scroll', () => {  // 좌우로 옮기면 보이는 구간이 바뀌므로 세로축을 다시 맞춘다
                const s = zoomOf();
                if (!s || Math.abs(s.left - el.scrollLeft) < 1) return;
                s.left = el.scrollLeft;
                clearTimeout(el._refit); el._refit = setTimeout(() => { if (el._plot && el.isConnected) plot(el, el._plot); }, 40);
            });
            el.addEventListener('dblclick', () => { const s = zoomOf(); if (s && s.z > 1) { s.z = 1; s.left = 0; plot(el, el._plot); } });
            el.addEventListener('mousedown', (ev) => { if (ev.button === 0 && el.scrollWidth > el.clientWidth + 1) { el._drag = { x: ev.clientX, left: el.scrollLeft }; ev.preventDefault(); } });
            el.addEventListener('mouseup', () => { el._drag = null; });
            el.addEventListener('mousemove', (ev) => {
                if (el._drag) { if (ev.buttons & 1) el.scrollLeft = el._drag.left - (ev.clientX - el._drag.x); else el._drag = null; }  // 끌어서 좌우 이동
                const p = el._plot, g = el._geo, tip = $('map-tip');
                if (!p || !g) return;
                const i = Math.max(0, Math.min(g.n - 1, Math.floor((ev.clientX - el.getBoundingClientRect().left + el.scrollLeft - g.padL) / g.step)));
                const fmt = (s) => ((s.axis === 'r' ? p.y2Fmt : p.yFmt) || ((v) => v.toLocaleString('en-US', { maximumFractionDigits: 2 })));
                tip.innerHTML = `<b style="color:var(--text-accent)">${esc((p.tipX || p.xFmt || String)(p.xs[i]))}</b>` + p.series.filter((s) => s.name && s.ys[i] != null && isFinite(s.ys[i]))
                    .map((s) => `<br><span style="color:${typeof s.color === 'function' ? s.color(s.ys[i]) : s.color}">■</span> ${esc(s.name)} ${fmt(s)(s.ys[i])}`).join('');
                placeTip(tip, ev);
            });
            el.addEventListener('mouseleave', () => { $('map-tip').hidden = true; el._drag = null; });
            new ResizeObserver(() => { if (el._plot && el.offsetParent) plot(el, el._plot); }).observe(el);
        }
    }
