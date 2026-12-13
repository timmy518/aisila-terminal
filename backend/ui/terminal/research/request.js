
    // 검색창 옆의 '최근 본 종목' 단추들 (새것이 앞, 10개까지). 맨 끝의 단추로 목록을 지운다
    function rsRenderRecent() {
        $('rs-recent').innerHTML = rsRecent.map((s) => `<button type="button" class="chip${s === rsSym ? ' on' : ''}" data-s="${esc(s)}">${esc(s)}</button>`).join('')
            + (rsRecent.length ? '<button type="button" class="chip" data-clear="1" title="최근 본 종목 목록을 지웁니다 (지금 보고 있는 종목은 그대로 열려 있습니다)">✕ 지우기</button>' : '');
    }

    // 부분마다 따로 받아서 먼저 온 것부터 그린다. 종목을 바꾸면 늦게 온 이전 종목 응답은 버린다
    function rsLoad() {
        const mine = ++rsSeq, sym = rsSym, base = `/api/mkt/stock/${encodeURIComponent(sym)}`;
        rs = {}; rsLoaded = sym;
        const domestic = rsKorean(sym);
        if (rsChartStop) rsChartStop();
        if (rsTickStop) rsTickStop();
        rsChartStop = rsTickStop = null; rsChartFor = '';
        $('rs-chart').innerHTML = '';
        for (const key of ['opt', 'short', 'insider', 'info', 'feed']) $('rs-' + key + '-sub').textContent = '';
        $('rs-opt-more').hidden = domestic;
        rsRenderRecent();
        ['rs-target', 'rs-opt', 'rs-info', 'rs-short', 'rs-insider', 'rs-feed'].forEach((id) => { $(id).innerHTML = '<div class="empty">불러오는 중...</div>'; });
        $('rs-vol').innerHTML = ''; $('rs-vol-sub').textContent = '';
        rsRenderHead();
        const part = (key, url, render) => getJSON(url).then((data) => { if (mine === rsSeq) { rs[key] = data; render(); } })
            .catch((err) => { if (mine === rsSeq) { rs[key + 'Err'] = true; render(); } console.warn(err); });
        part('summary', base, () => { rsRenderHead(); rsRenderInfo(); rsRenderTarget(); if (!domestic) rsRenderShort(); rsChart(); });
        part('analyst', base + '/analyst', rsRenderTarget);
        // TipRanks 애널리스트별 의견: 서버에 열쇠가 있을 때만 켜진다. 여기서는 이미 받아 둔 것만 읽는다 (TipRanks 호출 횟수를 쓰지 않는다)
        if (!domestic) getJSON('/api/mkt/tipranks').then((st) => {
            if (mine !== rsSeq) return;
            rs.tr = st; rsRenderTarget();
            if (st.enabled) return getJSON(base + '/tipranks').then((d) => { if (mine === rsSeq) { rs.trRows = d.rows; rs.trTs = d.ts; rsRenderTarget(); } });
        }).catch(() => {});
        part('intraday', base + '/intraday', rsRenderVol);
        part('news', base + '/news', rsRenderFeed);
        if (domestic) {
            $('rs-opt').innerHTML = '<div class="empty">미국 상장 종목에 제공하는 자료입니다.</div>';
            rsFetchShortKr(mine, base);
            rsRenderFeed();
            rsFetchDart(1, true);
            return;
        }
        part('filings', base + '/filings', rsRenderFeed);
        part('insider', base + '/insider', rsRenderInsider);
        part('short', base + '/short', rsRenderShort);
        loadOptions(sym).then((data) => { if (mine === rsSeq) { rs.options = data; rsRenderOpt(); } }).catch((err) => { if (mine === rsSeq) { rs.optionsErr = true; rsRenderOpt(); } console.warn(err); });
    }
