    function simulationCurves(S, end) {
        const xs = [], atEnd = [], atDay = [];
        for (let i = 0; i <= 120; i++) { const X = S * (0.7 + i * 0.005); xs.push(X); atEnd.push(simPnl(X, end)); atDay.push(simPnl(X, sim.day)); }
        return {xs, atEnd, atDay};
    }
