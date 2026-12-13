    function plotMarkers(o, xOf, padT, h) {
        let svg = '';
        (o.marks || []).forEach((m) => {
            if (m.x == null || !isFinite(m.x)) return;
            const x = xOf(m.x);
            svg += `<line x1="${x}" x2="${x}" y1="${padT}" y2="${padT + h}" stroke="${m.color || '#888'}" stroke-dasharray="3 3"/><text x="${x}" y="${padT - 4}" text-anchor="middle" style="fill:${m.color || '#aaa'}">${esc(m.label)}</text>`;
        });
        return svg;
    }
