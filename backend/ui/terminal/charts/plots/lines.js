    function plotLines(o, xAt, yAt) {
        let svg = '';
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
        return svg;
    }
