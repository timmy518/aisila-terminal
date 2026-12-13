    function labCurve(v, empty) {
        const pairs = String(v.curve || '').split(',').map((p) => p.trim()).filter(Boolean).map((p) => { const m = p.match(/^([A-Za-z]\d*)\s*=\s*([\d.]+)$/); return m ? [m[1], Number(m[2])] : null; }).filter((p) => p && byVar(p[0])).sort((p, q) => p[1] - q[1]);
        if (pairs.length < 2) return empty('수익률곡선: 오른쪽 "보기"에서 "A=0.25, B=2, C=10"처럼 자료마다 만기(년)를 적으세요');
        const last = Math.max(...pairs.map(([n]) => { const s = byVar(n).s; return s.t[s.t.length - 1]; }));
        const want = String(v.dates || '').split(',').map((d) => d.trim()).filter(Boolean);
        const days = want.length ? want.map((d) => { try { return [d, F.toDay(d)]; } catch (e) { return null; } }).filter(Boolean) : [['최근', last], ['1달 전', last - 30], ['3달 전', last - 91], ['1년 전', last - 365]];
        const colors = ['#ffb000', '#00bfff', '#22dd66', '#b388ff', '#ff4444', '#e6d35c'];
        const rowsAt = days.map(([label, d]) => [label, pairs.map(([n]) => { const s = byVar(n).s, i = F.indexAt(s, d); return i >= 0 && d - s.t[i] <= 40 ? s.v[i] : NaN; })]);
        return { spec: { xMode: 'number', xUnit: '년', panes: [{ log: { l: false }, series: rowsAt.map(([label, ys], k) => ({ name: label, color: colors[k % colors.length], type: 'line', width: 2, axis: 'l', x: pairs.map((p) => p[1]), y: ys })) }] },
            html: tableHtml({ cols: ['시점'].concat(pairs.map(([n, y]) => `${y}년 (${n})`)).concat(['장단기 차 (끝−처음)']), rows: rowsAt.map(([label, ys]) => [label].concat(ys).concat([ys[ys.length - 1] - ys[0]])) }, '수익률곡선 · 그 날짜(또는 직전 40일 안)의 값') };
    }
