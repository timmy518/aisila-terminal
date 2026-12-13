    function plotPositions(o, n, padL, padT, h, step, ranges) {
        const xAt = (i) => padL + step * (i + 0.5), yAt = (v, axis) => padT + h - (v - ranges[axis][0]) / (ranges[axis][1] - ranges[axis][0]) * h;
        const xOf = (value) => {  // 값이 xs 사이에 있을 때의 위치 (현재가 표시용)
            if (value <= o.xs[0]) return xAt(0);
            if (value >= o.xs[n - 1]) return xAt(n - 1);
            let i = 0;
            while (i < n - 2 && o.xs[i + 1] < value) i++;
            return xAt(i + (value - o.xs[i]) / (o.xs[i + 1] - o.xs[i]));
        };
        return {xAt, yAt, xOf};
    }
