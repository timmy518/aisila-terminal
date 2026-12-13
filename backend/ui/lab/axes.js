    // 축: 한 칸에 왼쪽·오른쪽 몇 개든 (10-28 사용자 "3개이상의 자료추가부턴 … 하나의 창에서 다수의 지표를 겹쳐서 볼수있게끔해" · "사용자 의향에 따라 더늘어나게").
    // 자료는 첫 칸에 겹치고, 크기가 비슷한 축이 있으면 그 축을 같이 쓰고 없으면 축이 적은 쪽에 하나 더 연다 (눈금 글자는 그 자료의 색 — lab_chart.js).
    // 축 이름: 'l'·'r'(쪽의 1번째), 'l2'·'r2'…  자료마다 고르기에 '지금 쓰는 축 + 왼쪽·오른쪽 새 축'이 나와 사용자가 얼마든지 늘린다
    const axisId = (side, n) => (n <= 1 ? side : side + n), slotOf = (a) => Number(String(a).slice(1)) || 1;
    const axisLabel = (a) => (String(a)[0] === 'r' ? '오른쪽 ' : '왼쪽 ') + slotOf(a);
    const byAxis = (a, b) => slotOf(a) - slotOf(b) || (a[0] === b[0] ? 0 : a[0] === 'l' ? -1 : 1);
    function axesIn(pane, except) {  // 그 칸에서 다른 자료가 쓰는 축들 (안쪽부터)
        return [...new Set(ws.items.filter((x) => x !== except && x.show && x.pane === pane && F.isSeries(valueOf(x))).map((x) => x.axis || 'l'))].sort(byAxis);
    }
    function freshAxes(pane, except) {  // 그 칸에서 새로 열 축: [축이 적은 쪽 먼저, 다른 쪽]
        const used = axesIn(pane, except), top = (side) => used.filter((a) => a[0] === side).reduce((m, a) => Math.max(m, slotOf(a)), 0);
        const l = axisId('l', top('l') + 1), r = axisId('r', top('r') + 1);
        return top('l') <= top('r') ? [l, r] : [r, l];
    }
    function fitsAxis(it, mine, pane, axis) {  // 그 축에 이미 있는 자료와 함께 그려도 어느 한쪽이 납작해지지 않는가
        const there = ws.items.filter((x) => x !== it && x.show && x.pane === pane && (x.axis || 'l') === axis && F.isSeries(valueOf(x))).map((x) => scaleOf(valueOf(x))).filter(Boolean);
        if (!there.length) return 'empty';
        const lo = Math.min(mine[0], ...there.map((r) => r[0])), hi = Math.max(mine[1], ...there.map((r) => r[1])), least = Math.min(mine[1] - mine[0], ...there.map((r) => r[1] - r[0]));
        return least > 0 && (hi - lo) / least <= 4 ? 'alike' : '';
    }
    function axisIn(it, mine, pane) {  // 그 칸에서 같이 쓸 축(크기가 비슷한 축) → 없으면 새 축
        return axesIn(pane, it).find((a) => fitsAxis(it, mine, pane, a) === 'alike') || freshAxes(pane, it)[0];
    }
