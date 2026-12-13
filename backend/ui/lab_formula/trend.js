    def('reachslope', '기울기도달시점', C5, '지금의 가속이 이어질 때, 평균 기울기가 목표 기울기에 닿기까지 남은 칸 수', ['s:자료', 'n:목표기울기'], 'num', (s, target) => { const a = vals(s), b = slopeOf(a), acc = 2 * ols(a, polyX(a.length, 2)).beta[2]; return (target - b) / acc; });
    def('reachlevel', '수준도달시점', C5, '맞춘 추세(차수 1 직선, 2 곡선)를 연장할 때, 값이 목표 수준에 닿기까지 남은 칸 수 (닿지 않으면 빈값)', ['s:자료', 'n:목표값', 'n:차수=1'], 'num', (s, target, deg) => {
        const a = vals(s), r = ols(a, polyX(a.length, Math.round(deg) === 2 ? 2 : 1)), t0 = a.length - 1, [c0, c1, c2] = [r.beta[0] - target, r.beta[1], r.beta[2] || 0];
        const roots = c2 ? (c1 * c1 - 4 * c2 * c0 >= 0 ? [(-c1 + Math.sqrt(c1 * c1 - 4 * c2 * c0)) / (2 * c2), (-c1 - Math.sqrt(c1 * c1 - 4 * c2 * c0)) / (2 * c2)] : []) : [-c0 / c1];
        const ahead = roots.map((t) => t - t0).filter((h) => h >= 0).sort((p, q) => p - q); return ahead.length ? ahead[0] : NaN; });
