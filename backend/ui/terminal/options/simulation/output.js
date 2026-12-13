    function paintSimulation({S, end, cost, pop, xs, atEnd, atDay, even, slope, hi, lo}) {
        const money = (v) => (v < 0 ? '−$' : '$') + big(Math.abs(v));
        $('sim-stats').innerHTML = kvCell(cost >= 0 ? '순비용 (지불)' : '순수취 (받음)', money(Math.abs(cost))) + kvCell('최대 이익', slope > 1e-6 ? '제한 없음' : money(hi), 'up') + kvCell('최대 손실', slope < -1e-6 ? '제한 없음' : money(lo), 'down')
            + kvCell('손익분기', even.length ? even.map((v) => usd(v)).join(' · ') : '없음') + kvCell('수익 확률 (추정)', `${Math.round(pop * 100)}%`) + kvCell('만기까지', `${Math.round(end)}일`);
        plot($('op-p1'), { xs, zero: true, xFmt: (v) => v.toFixed(0), tipX: (v) => `주가 ${usd(v)}`, yFmt: money, marks: [{ x: S, label: `현재가 ${usd(S)}`, color: '#ffffff' }].concat(even.map((v) => ({ x: v, label: usd(v), color: '#888' }))),
            series: [{ name: '만기 손익', color: 'var(--text-accent)', ys: atEnd, width: 2 }, { name: sim.day === 0 ? '오늘' : `${sim.day}일 뒤`, color: 'var(--text-blue)', ys: atDay }] });
    }
