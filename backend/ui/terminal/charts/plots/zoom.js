    function bindPlotZoom(el, redraw) {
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
                redraw(el, p);
            } else if (el.scrollWidth > el.clientWidth + 1) { el.scrollLeft += ev.deltaY; ev.preventDefault(); }  // 확대 기능이 없는 긴 그림은 휠로 좌우 이동
        }, { passive: false });
        el.addEventListener('scroll', () => {  // 좌우로 옮기면 보이는 구간이 바뀌므로 세로축을 다시 맞춘다
            const s = zoomOf();
            if (!s || Math.abs(s.left - el.scrollLeft) < 1) return;
            s.left = el.scrollLeft;
            clearTimeout(el._refit); el._refit = setTimeout(() => { if (el._plot && el.isConnected) redraw(el, el._plot); }, 40);
        });
        el.addEventListener('dblclick', () => { const s = zoomOf(); if (s && s.z > 1) { s.z = 1; s.left = 0; redraw(el, el._plot); } });
    }
