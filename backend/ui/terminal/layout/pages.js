    const stepTop = (d) => showPage(topIdx(TOPS[(TOPS.indexOf(topKey(PAGES[pageIdx])) + d + TOPS.length) % TOPS.length]));  // ◀ ▶ 는 위 탭 단위로

    function showPage(idx) {
        pageIdx = (idx + PAGES.length) % PAGES.length;
        const page = PAGES[pageIdx];
        PAGES.forEach((p) => $('page-' + p.id).classList.toggle('active', p === page));
        if (page.group) store.set('grp:' + page.group, page.id);
        $('pages').classList.toggle('ana', page.group === 'ana');
        $('ana-tabs').innerHTML = page.group !== 'ana' ? ''
            : PAGES.map((p, i) => (p.group === 'ana' ? `<button type="button" class="chip${i === pageIdx ? ' on' : ''}" data-go="${i}">${p.label}</button>` : '')).join('');
        const frame = $('cashflow-frame');
        if (page.id === 'cashflow' && !frame.getAttribute('src')) frame.src = '/cashflow';  // 처음 열 때만 불러온다
        $('pager').innerHTML = `<button type="button" data-go="prev" aria-label="이전 페이지">◀</button>`
            + TOPS.map((key) => { const on = topKey(page) === key, i = on ? pageIdx : topIdx(key); return `<button type="button" data-go="${i}" class="${on ? 'on' : ''}">${GROUPS[key] || PAGES[i].label}</button>`; }).join('')
            + `<button type="button" data-go="next" aria-label="다음 페이지">▶</button>`;
        history.replaceState(null, '', '#' + page.id);
        if (page.id === 'market' || page.id === 'map') renderHeat();
        if (page.id === 'charts' && !chartsBuilt) buildCharts();  // 차트는 무거워서 처음 열 때 만든다
        if (page.id === 'perp') dvStart(); else dvStop();  // 무기한 선물 탭을 볼 때만 거래소에 붙는다
        if (page.id === 'deriv') opLoad();
        if (page.id === 'lab') labOpen();
        if (page.id === 'osint') sourceWorkspace.open();
        if (page.id === 'atlas') atlasOpen();
        if (page.id === 'research' && rsLoaded !== rsSym) rsLoad();
        jobs.forEach(runJob);  // 이 페이지에서만 도는 갱신을 바로 시작한다
    }
