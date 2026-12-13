    function bindPlotEvents(el, redraw) {
        if (!el._bound) {
            el._bound = true;
            bindPlotZoom(el, redraw);
            el.addEventListener('mousedown', (ev) => { if (ev.button === 0 && el.scrollWidth > el.clientWidth + 1) { el._drag = { x: ev.clientX, left: el.scrollLeft }; ev.preventDefault(); } });
            el.addEventListener('mouseup', () => { el._drag = null; });
            el.addEventListener('mousemove', (ev) => {
                if (el._drag) { if (ev.buttons & 1) el.scrollLeft = el._drag.left - (ev.clientX - el._drag.x); else el._drag = null; }  // 끌어서 좌우 이동
                showPlotHint(el, ev);
            });
            el.addEventListener('mouseleave', () => { $('map-tip').hidden = true; el._drag = null; });
            new ResizeObserver(() => { if (el._plot && el.offsetParent) redraw(el, el._plot); }).observe(el);
        }
    }
