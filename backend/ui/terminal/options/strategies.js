
    // ---- 손익 시뮬레이션: 전략을 고르거나 다리를 고쳐서, 만기와 그 전 날짜의 손익을 본다
    const SIM_TPL = {
        longcall: ['콜 매수', (k) => [[1, 'C', k(0)]]], longput: ['풋 매수', (k) => [[1, 'P', k(0)]]],
        covered: ['커버드 콜', (k) => [[100, 'S', 0], [-1, 'C', k(0.05)]]], protective: ['보호 풋', (k) => [[100, 'S', 0], [1, 'P', k(-0.05)]]],
        bullcall: ['불 콜 스프레드', (k) => [[1, 'C', k(0)], [-1, 'C', k(0.05)]]], bearput: ['베어 풋 스프레드', (k) => [[1, 'P', k(0)], [-1, 'P', k(-0.05)]]],
        straddle: ['스트래들 매수', (k) => [[1, 'C', k(0)], [1, 'P', k(0)]]], strangle: ['스트랭글 매수', (k) => [[1, 'C', k(0.05)], [1, 'P', k(-0.05)]]],
        condor: ['아이언 콘도르', (k) => [[1, 'P', k(-0.1)], [-1, 'P', k(-0.05)], [-1, 'C', k(0.05)], [1, 'C', k(0.1)]]],
        butterfly: ['콜 버터플라이', (k) => [[1, 'C', k(-0.05)], [-2, 'C', k(0)], [1, 'C', k(0.05)]]]
    };
    const simNear = (e, target) => e.strikes.reduce((a, b) => Math.abs(b - target) < Math.abs(a - target) ? b : a);
    function simApply(tpl) {
        const d = opData, e = opExpiry();
        sim.tpl = tpl; sim.day = 0;
        sim.legs = SIM_TPL[tpl][1]((pct) => simNear(e, d.spot * (1 + pct))).map(([q, kind, strike]) => ({ q, kind, exp: opExp, strike }));
    }
    const simRow = (leg) => leg.kind === 'S' ? null : (leg.kind === 'C' ? opData.expiries[leg.exp].call : opData.expiries[leg.exp].put).get(leg.strike);
    const simEntry = (leg) => leg.kind === 'S' ? opData.spot : optMid(simRow(leg));
    function simPnl(X, day) {
        return sim.legs.reduce((total, leg) => {
            if (leg.kind === 'S') return total + leg.q * (X - opData.spot);
            const e = opData.expiries[leg.exp], row = simRow(leg), iv = row && row[6] > 0 ? row[6] : (optAtm(e, opData.spot) || {}).iv || 0.3;
            return total + leg.q * 100 * (bsPrice(leg.kind, X, leg.strike, Math.max(0, e.dte - day) / 365, iv) - simEntry(leg));
        }, 0);
    }
