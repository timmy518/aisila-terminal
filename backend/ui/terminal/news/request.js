    let newsSoon = 0;
    async function loadNews() {
        const data = await getJSON('/api/mkt/news');
        news = data.items;
        watchScan(news); asOf('news-count', data.ts);
        renderNews();
        // 서버가 새 제목을 번역하는 중이면 30초를 기다리지 않고 5초 뒤에 다시 받는다 (새로고침 없이 번역된 제목이 뜨게)
        clearTimeout(newsSoon);
        if (data.translating) newsSoon = setTimeout(() => { if (!document.hidden && onPage('market')) loadNews().catch((err) => console.warn(err)); }, 5000);
    }
