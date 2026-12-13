    function simulationBounds(S, end) {
        // 손익분기·최대 손익은 더 넓은 범위에서 찾는다
        const wide = []; for (let i = 0; i <= 600; i++) { const X = S * i * 0.005; wide.push([X, simPnl(X, end)]); }
        const even = [];
        for (let i = 1; i < wide.length; i++) if ((wide[i - 1][1] < 0) !== (wide[i][1] < 0)) even.push(wide[i - 1][0] + (wide[i][0] - wide[i - 1][0]) * (0 - wide[i - 1][1]) / (wide[i][1] - wide[i - 1][1]));
        const slope = simPnl(S * 5, end) - simPnl(S * 4.9, end), values = wide.map((p) => p[1]), hi = Math.max(...values), lo = Math.min(...values);
        return {even, slope, hi, lo};
    }
