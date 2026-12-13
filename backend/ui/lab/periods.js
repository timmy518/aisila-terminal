
    // ---------------------------------------------------------------- 구간 대조: 같은 자료의 여러 시기(구간)를 기준일에 맞춰 겹친다
    // 가로축은 기준일부터 지난 기간(단위: 개월·주·일). 구간마다 좌우로 밀 수 있다(이동). 이동 −2면 그 곡선을 2칸 앞당긴 것이다
    const monthKey = (day) => { const d = new Date(day * 86400000); return d.getUTCFullYear() * 12 + d.getUTCMonth(); }, weekKey = (day) => Math.floor((day + 3) / 7);
    // 자료의 점은 '몇 번째 달(주)인지'로 센다: 기준일이 든 달이 0, 다음 달이 1. 날짜 대입은 날짜까지 따져 소수로 센다
    const periods = (from, to, unit) => (unit === 'D' ? to - from : unit === 'W' ? weekKey(to) - weekKey(from) : monthKey(to) - monthKey(from));
    const elapsed = (from, to, unit) => { if (unit === 'D') return to - from; if (unit === 'W') return (to - from) / 7; const a = new Date(from * 86400000), b = new Date(to * 86400000); return monthKey(to) - monthKey(from) + (b.getUTCDate() - a.getUTCDate()) / 30.4375; };
    const addPeriods = (day, n, unit) => { if (unit === 'D') return Math.round(day + n); if (unit === 'W') return Math.round(day + n * 7); const whole = Math.floor(n), d = new Date(day * 86400000); d.setUTCMonth(d.getUTCMonth() + whole); return Math.round(d.getTime() / 86400000 + (n - whole) * 30.4375); };
    const safe = (fn) => { try { const v = fn(); return typeof v === 'number' && isFinite(v) ? v : NaN; } catch (e) { return NaN; } };
    function cmpSource() {
        const it = ws.items.find((x) => x.var === ws.compare.target), s = it && valueOf(it);
        if (!F.isSeries(s)) return null;
        const order = { D: 0, W: 1, M: 2, Q: 3, A: 4 }, unit = ws.compare.unit;
        return order[F.freqOf(s)] < order[unit] ? F.run(`resample(S, '${unit}', '${ws.compare.how}')`, { vars: new Map([['S', s]]), fns: new Map() }) : s;  // 자료가 단위보다 촘촘하면 단위에 맞춰 모은다
    }
