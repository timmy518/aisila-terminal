    function plotBars(o, step, ranges, xAt, yAt) {
        let svg = '';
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
        return svg;
    }
