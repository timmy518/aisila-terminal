
    // ---------------------------------------------------------------- 그림·종목 검색·옵션 계산 (리서치 탭과 파생 탭의 옵션 보기가 같이 쓴다)

    // 선·막대 그림. x는 순서대로 같은 간격으로 놓는다(행사가, 만기, 시각 등).
    // o = { xs, series: [{ ys, type: 'line' | 'bar', color, axis: 'r'(오른쪽 축), dash, name, width, dots }], xFmt, yFmt, y2Fmt, marks: [{ x, label, color }], zero,
    //       minStep(x 한 칸의 최소 너비. 칸이 많아 다 안 들어가면 옆으로 스크롤된다), focus(처음에 가운데로 오게 할 x 값), axisColor: { l, r }(축 숫자 색) }
    //       zoom(확대 상태를 기억할 이름. 주면 처음에는 전체가 한 화면에 들어오고, 마우스 휠로 가로 확대·축소, 끌어서 좌우 이동, 두 번 누르면 처음으로)
    function plot(el, o) {
        el._plot = o;
        const W0 = el.clientWidth, H = el.clientHeight, n = o.xs.length;
        if (W0 < 80 || H < 60 || !n) { el.innerHTML = n ? '' : '<div class="empty">표시할 자료가 없습니다</div>'; return; }
        const {padL, padR, padT, sig, zs, W, wide, w, h, step, seen} = plotLayout(o, W0, H, n);
        const ranges = plotRanges(o, n, seen);
        const {xAt, yAt, xOf} = plotPositions(o, n, padL, padT, h, step, ranges);
        let {svg, axis} = plotAxes(o, {n, w, W, H, ranges, xAt, yAt, padL, padR});
        svg += plotBars(o, step, ranges, xAt, yAt);
        svg += plotLines(o, xAt, yAt);
        svg += plotMarkers(o, xOf, padT, h);
        showPlot(el, o, svg, axis, xOf, {wide, W, W0, H, n, padL, padR, padT, h, step, sig, zs});
        if (!el._bound) {
            el._bound = true;
            bindPlotZoom(el, plot);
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
