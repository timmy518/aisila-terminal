    if (!SOC_PLATS.some(([id]) => id === socPlat)) { socPlat = 'all'; store.set('socPlat', socPlat); }
    function renderSocial() {
        const freshAfter = Date.now() / 1000 - 180, c = socCounts, q = socQuery.trim();
        $('nw-soc-sub').textContent = c.accounts ? `계정 ${c.accounts.toLocaleString()}곳 중 ${(c.with_posts || 0).toLocaleString()}곳에 글 · 최근 48시간 ${(c.total || 0).toLocaleString()}건 중 이 조건 ${(c.matched || 0).toLocaleString()}건${c.matched > socAll.length ? ` (최신 ${socAll.length.toLocaleString()}건 표시)` : ''}${q ? ` · "${q}" 찾는 중` : ''}` : '';
        $('nw-soc-list').innerHTML = socAll.map((n) => `<div class="os-news-line"><a class="news-row soc-row${n.ts > freshAfter ? ' fresh' : ''}${n.grp === 'partisan' ? ' partisan' : ''}" href="${esc(n.link)}" target="_blank" rel="noopener noreferrer"><span class="ago">${ago(n.ts)}</span><span class="cat">${SOC_GRP_NAME[n.grp] || ''}</span><span class="src"><span class="plat">${SOC_PLAT_NAME[n.plat] || ''}</span> ${esc(n.src)}</span><span class="ttl" title="${esc(n.title)}">${esc(newsTitle(n))}</span></a><button type="button" class="chip" data-os-entry aria-label="이 글의 관련 공개자료">검증</button></div>`).join('')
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
