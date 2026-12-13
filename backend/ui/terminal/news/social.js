
    // ---- 뉴스 탭 '소셜·OSINT' (10-27 사용자: "소셜 오픈소스 정보계정위주로해서 별도 하위탭 신설한뒤에 그부분에 대해서만 볼수있게해" · "텔레그램도 넣어" · "금융쪽도 … 트럼프의 트루스소셜이나 …" · "더 추가할수있는만큼")
    // 서버(market.py FEEDS_SOCIAL)가 Bluesky·트루스소셜·블로그 글을 모아 /api/mkt/news/social로 준다. 확인되지 않은 글·진영 선전이 섞이므로 뉴스 목록·시장 탭·속보·낱말 감시와 섞지 않고 여기서만 보인다.
    // 계정이 수천 곳이라 묶음·출처·찾는 말은 서버가 걸러 최신 1,000건만 준다(칩을 바꾸거나 찾는 말을 넣으면 다시 묻는다)
    const SOC_GRPS = [['all', '전체'], ['osint', '오픈소스 정보·분석'], ['alert', '공식 경보·군'], ['monitor', '감시'], ['figures', '주요 인물·당국'], ['finance', '금융·경제'], ['corp', '기업·빅테크'], ['media', '언론'], ['partisan', '진영 채널(선전 주의)']];
    const SOC_GRP_NAME = { osint: 'OSINT', alert: '경보·군', monitor: '감시', figures: '인물', finance: '금융', corp: '기업', media: '언론', partisan: '진영' };
    const SOC_PLATS = [['all', '전체'], ['bsky', 'Bluesky'], ['truth', '트루스소셜'], ['rss', '블로그·RSS']];
    const SOC_PLAT_NAME = { bsky: 'BS', truth: 'TS', rss: 'RSS' };
    // 번역은 화면에 띄워진 글만 (사용자 "화면에 띄워지는건들만 하도록해"): 처음 위쪽 150건, 내려 보다 번역된 끝에 가까워지면 150건씩 더 — 서버에 tr로 알린다
    const SOC_TR_STEP = 150;
    let nwView = store.get('nwView', 'news'), socAll = [], socCounts = {}, socGrp = store.get('socGrp2', 'osint,alert,monitor,figures,finance,corp'), socPlat = store.get('socPlat', 'all'), socQuery = '', socSoon = 0, socTyping = 0, socTr = SOC_TR_STEP, socScroll = 0;
    if (!SOC_PLATS.some(([id]) => id === socPlat)) { socPlat = 'all'; store.set('socPlat', socPlat); }
    function renderSocial() {
        const freshAfter = Date.now() / 1000 - 180, c = socCounts, q = socQuery.trim();
        $('nw-soc-sub').textContent = c.accounts ? `계정 ${c.accounts.toLocaleString()}곳 중 ${(c.with_posts || 0).toLocaleString()}곳에 글 · 최근 48시간 ${(c.total || 0).toLocaleString()}건 중 이 조건 ${(c.matched || 0).toLocaleString()}건${c.matched > socAll.length ? ` (최신 ${socAll.length.toLocaleString()}건 표시)` : ''}${q ? ` · "${q}" 찾는 중` : ''}` : '';
        $('nw-soc-list').innerHTML = socAll.map((n) => `<a class="news-row soc-row${n.ts > freshAfter ? ' fresh' : ''}${n.grp === 'partisan' ? ' partisan' : ''}" href="${esc(n.link)}" target="_blank" rel="noopener noreferrer"><span class="ago">${ago(n.ts)}</span><span class="cat">${SOC_GRP_NAME[n.grp] || ''}</span><span class="src"><span class="plat">${SOC_PLAT_NAME[n.plat] || ''}</span> ${esc(n.src)}</span><span class="ttl" title="${esc(n.title)}">${esc(newsTitle(n))}</span></a>`).join('')
            || '<div class="empty">' + (c.total ? '이 조건의 글이 없습니다' : '아직 받은 글이 없습니다 (서버가 켜진 뒤 20분 동안 계정을 차례로 받습니다)') + '</div>';
        $('nw-soc-orig').classList.toggle('on', newsOrig);
    }
    async function loadSocial() {
        if (nwView !== 'social') return;
        const qs = new URLSearchParams({ grp: socGrp === 'all' ? '' : socGrp, plat: socPlat === 'all' ? '' : socPlat, q: socQuery.trim(), limit: '1000', tr: String(socTr) });
        const data = await getJSON('/api/mkt/news/social?' + qs.toString());
        socAll = data.items || []; socCounts = data.counts || {};
        asOf('nw-soc-sub', data.ts);
        renderSocial();
        clearTimeout(socSoon);  // 번역 중이면 5초 뒤에 다시
        if (data.translating) socSoon = setTimeout(() => { if (!document.hidden && onPage('news')) loadSocial().catch((err) => console.warn(err)); }, 5000);
    }
    const socReload = () => { $('nw-soc-list').scrollTop = 0; socTr = SOC_TR_STEP; loadSocial().catch((err) => console.warn(err)); };  // 조건을 바꾸면 번역도 위쪽 150건부터
