
    // 탭 목록. group 이 같은 페이지는 위 탭 줄에서 한 단추로 묶고, 그 안에서는 #ana-tabs 하위 탭 줄로 고른다 (10-28: 리서치·매크로·랩·전쟁 → 분석)
    // 페이지 id(#research 같은 주소·단축키 이름)는 그대로라 다른 칸에서 리서치를 바로 여는 것도 그대로 된다
    const PAGES = [{ id: 'market', label: '시장' }, { id: 'news', label: '뉴스' }, { id: 'map', label: '지도' }, { id: 'atlas', label: '관제' },
        { id: 'research', label: '리서치', group: 'ana' }, { id: 'macro', label: '매크로', group: 'ana' }, { id: 'lab', label: '랩', group: 'ana' }, { id: 'war', label: '전쟁', group: 'ana' },
        { id: 'deriv', label: '파생' }, { id: 'charts', label: '차트' }, { id: 'perp', label: '무기한 선물' }, { id: 'cashflow', label: '현금흐름' },
        { id: 'osint', label: '공개자료', group: 'ana' }];  // 기존 페이지 번호와 분석 하위 탭의 순서를 유지한다.
    const GROUPS = { ana: '분석' };
    let pageIdx = 0;
    const onPage = (id) => PAGES[pageIdx].id === id;
    const topKey = (p) => p.group || p.id;  // 위 탭 줄의 칸: 묶음이면 묶음 이름, 아니면 페이지
    const TOPS = [...new Set(PAGES.map(topKey))];
    // 묶음을 열면 그 안에서 마지막에 본 하위 탭으로 (이 브라우저에 기억)
    const groupPage = (g) => { const last = store.get('grp:' + g, ''), i = PAGES.findIndex((p) => p.group === g && p.id === last); return i >= 0 ? i : PAGES.findIndex((p) => p.group === g); };
    const topIdx = (key) => (GROUPS[key] ? groupPage(key) : PAGES.findIndex((p) => p.id === key));
