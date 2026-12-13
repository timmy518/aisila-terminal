    function place(it, s) {
        const mine = scaleOf(s);
        if (!mine) return;
        if (it.kind === 'data') { it.pane = 1; it.axis = axisIn(it, mine, 1); return; }  // 자료: 늘 첫 칸에 겹친다 (축은 필요한 만큼)
        for (const pane of [1, 2, 3, 4]) for (const axis of ['l', 'r']) {  // 공식 결과: 예전처럼 — 첫 칸 자료와 크기가 다르면 아래 칸으로
            const fit = fitsAxis(it, mine, pane, axis);
            if (fit === 'alike' || (fit === 'empty' && pane > 1)) { it.pane = pane; it.axis = axis; return; }
        }
    }
    function axisChoices(it) {  // 자료 하나의 축 고르기: 그 칸에서 쓰는 왼쪽 축들 · 왼쪽 새 축 · 쓰는 오른쪽 축들 · 오른쪽 새 축
        const used = [...new Set(axesIn(it.pane || 1, it).concat([it.axis || 'l']))].sort(byAxis), top = (side) => used.filter((a) => a[0] === side).reduce((m, a) => Math.max(m, slotOf(a)), 0);
        return ['l', 'r'].flatMap((side) => used.filter((a) => a[0] === side).map((a) => [a, axisLabel(a)]).concat([[axisId(side, top(side) + 1), axisLabel(axisId(side, top(side) + 1)) + ' (새 축)']]));
    }
    function moveToPane(it, pane) {  // 칸을 바꾸면 그 칸에서 맞는 축을 고른다 (그대로 두면 다른 자료와 한 축에 겹쳐 납작해질 수 있다)
        it.pane = pane;
        const v = valueOf(it), mine = F.isSeries(v) ? scaleOf(v) : null;
        if (mine) it.axis = axisIn(it, mine, pane);
    }
