    // 묶기 적용: list(걸러진 기사, 새것부터)에서 묶음의 나머지는 숨기고, 펼친 대표(open)의 나머지는 대표 바로 아래에 둔다. vis: 걸러진 기사인가
    function foldNews(all, list, vis, open) {
        if (!SET.group) return { rows: list, folded: 0, count: new Map(), open };
        groupNews(all);
        const rows = [], count = new Map(); let folded = 0;
        list.forEach((n) => {
            if (n.gHead && vis(n.gHead)) { folded++; return; }  // 대표가 걸러져 안 보이면 이 기사는 그냥 보여 준다
            rows.push(n);
            const members = (n.gMembers || []).filter(vis);
            if (members.length) { count.set(n.id, members.length); if (open.has(n.id)) rows.push(...members); }
        });
        return { rows, folded, count, open };
    }
    const foldBadge = (n, shown) => (shown.count.has(n.id) ? `<button type="button" class="more" data-g="${esc(n.id)}" title="같은 소식을 쓴 다른 매체 (눌러서 펼치기·접기)">외 ${shown.count.get(n.id)}곳</button>` : '');
    const rowClass = (n, shown, freshAfter, ww) => `news-row${n.ts > freshAfter ? ' fresh' : ''}${n.gHead && shown.open.has(n.gHead.id) ? ' member' : ''}${ww.length && watchHit(n, ww) ? ' watch' : ''}`;
    const newsOpen = new Set(), nwOpen = new Set();
    const toggleFold = (box, open, render) => { box.addEventListener('click', (ev) => { const g = ev.target.closest('[data-g]'); if (!g) return; ev.preventDefault(); ev.stopPropagation(); if (!open.delete(g.dataset.g)) open.add(g.dataset.g); render(); }); };

    function renderNewsBar() {
        const left = news.filter((n) => n.lang !== 'ko' && !n.ko).length, btn = $('news-tr');
        if (!left && !trBusy) trMsg = '';
        btn.textContent = trBusy ? '번역 중' : left ? `번역 ${left}` : '번역';
        btn.disabled = trBusy || !left;
        btn.title = left ? `자동 번역이 안 된 제목 ${left}건만 골라 번역을 요청합니다` : '외국어 제목이 모두 번역돼 있습니다';
        $('news-orig').classList.toggle('on', newsOrig);
        $('news-ko-note').textContent = trMsg;
    }
