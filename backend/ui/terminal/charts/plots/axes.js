    function plotAxes(o, {n, w, W, H, ranges, xAt, yAt, padL, padR}) {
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
        return {svg, axis};
    }
