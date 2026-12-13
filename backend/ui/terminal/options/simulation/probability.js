    function simulationProbability(d, legs, S, end) {
        // 수익 확률: 만기 주가가 로그정규분포(등가격 IV)를 따른다고 볼 때 손익이 0보다 클 확률
        const atm = legs.length ? optAtm(d.expiries[legs[0].exp], S) : null, iv = atm && atm.iv ? atm.iv : 0.3, T = Math.max(end, 0.5) / 365;
        let pop = 0;
        for (let z = -4; z <= 4; z += 0.05) if (simPnl(S * Math.exp((RATE - iv * iv / 2) * T + iv * Math.sqrt(T) * z), end) > 0) pop += normPdf(z) * 0.05;
        return pop;
    }
