
    // 하루치 전부: 한 번 켜면 5분마다 하루치를 다시 받고, 그 사이에는 최신 3,000건만 받아 앞에 합친다 (서버를 다시 켜기 전에는 limit이 무시돼 3,000건 그대로다)
    let nwFull = false, nwFullAt = 0;
    async function loadAllNews() {
        const full = nwFull && Date.now() - nwFullAt > 300000;
        const data = await getJSON('/api/mkt/news?scope=all' + (full ? '&limit=15000' : ''));
        if (full) { nwFullAt = Date.now(); newsAll = data.items; }
        else if (nwFull) { const have = new Set(data.items.map((n) => n.id)); newsAll = data.items.concat(newsAll.filter((n) => !have.has(n.id))); }
        else newsAll = data.items;
        watchScan(newsAll); asOf('nw-count', data.ts);
        renderAllNews();
        clearTimeout(nwSoon);  // 서버가 새 제목을 번역하는 중이면 5초 뒤에 다시 받는다
        if (data.translating) nwSoon = setTimeout(() => { if (!document.hidden && onPage('news')) loadAllNews().catch((err) => console.warn(err)); }, 5000);
    }
