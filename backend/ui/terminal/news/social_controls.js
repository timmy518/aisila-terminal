    // 내려 볼 때: 화면 아래쪽에 보이는 글의 순번이 번역한 끝(socTr)의 30건 앞까지 오면 150건 더 번역하게 다시 묻는다
    $('nw-soc-list').addEventListener('scroll', () => {
        clearTimeout(socScroll);
        socScroll = setTimeout(() => {
            const box = $('nw-soc-list'), bottom = box.scrollTop + box.clientHeight, rows = box.querySelectorAll('.soc-row');
            let seen = 0;
            for (const r of rows) { if (r.offsetTop - box.offsetTop > bottom) break; seen++; }
            if (seen > socTr - 30 && socTr < socAll.length) { socTr += SOC_TR_STEP; loadSocial().catch((err) => console.warn(err)); }
        }, 300);
    });
    function setNwView(v) {
        nwView = v; store.set('nwView', v);
        $('page-news').classList.toggle('social', v === 'social');
        $('nw-view-note').textContent = v === 'social' ? 'Bluesky·트루스소셜·블로그 공개 글 · 확인되지 않은 글과 진영 선전이 섞입니다 — 뉴스 목록·시장 탭·속보·낱말 감시에는 넣지 않습니다' : '';
        if (v === 'social' && onPage('news')) loadSocial().catch((err) => console.warn(err));  // 다른 탭에 있으면 뉴스 탭에 들어올 때 every가 받는다
    }
    chips('nw-views', [['news', '뉴스'], ['social', '소셜·OSINT']], nwView, setNwView);
    setNwView(nwView);
    multiChips('nw-soc-grp', SOC_GRPS, socGrp, (v) => { socGrp = v; store.set('socGrp2', v); socReload(); });
    chips('nw-soc-plat', SOC_PLATS, socPlat, (v) => { socPlat = v; store.set('socPlat', v); socReload(); });
    $('nw-soc-q').addEventListener('input', () => { socQuery = $('nw-soc-q').value; clearTimeout(socTyping); socTyping = setTimeout(socReload, 400); });  // 다 친 뒤 0.4초에 서버에 묻는다

