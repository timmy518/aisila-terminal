    def('rebase', '기준100', C2, '기준일의 값을 100(또는 지정값)으로 맞춘다. 기준일을 비우면 처음 값', ['s:자료', 't:기준일?', 'n:기준값=100'], 'series', (s, d, base) => {
        const i = d ? indexAt(s, toDay(d)) : s.v.findIndex(ok); if (i < 0 || !ok(s.v[i]) || s.v[i] === 0) throw new Error('기준일에 값이 없습니다'); const b = s.v[i]; return map(s, (v) => v / b * base); });
    def('since', '기준일대비', C2, '기준일의 값과의 차이 (기준일이 0이 된다). 기준일을 비우면 처음 값', ['s:자료', 't:기준일?'], 'series', (s, d) => {
        const i = d ? indexAt(s, toDay(d)) : s.v.findIndex(ok); if (i < 0 || !ok(s.v[i])) throw new Error('기준일에 값이 없습니다'); const b = s.v[i]; return map(s, (v) => v - b); });
