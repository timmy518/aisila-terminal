    function showPlot(el, o, svg, axis, xOf, layout) {
        const {wide, W, W0, H, n, padL, padR, padT, h, step, sig, zs} = layout;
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
    }
