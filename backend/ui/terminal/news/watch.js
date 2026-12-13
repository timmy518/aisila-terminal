    function watchScan(items) {
        const words = watchWords();
        if (!SET.watchOn || !words.length) return;
        let fresh = 0;
        items.forEach((n) => {
            if (watch.seen.has(n.id) || n.ts * 1000 < (SET.watchSince || 0) - 900000) return;  // 감시를 켜기 15분 전보다 오래된 기사는 알리지 않는다
            const word = watchHit(n, words); if (!word) return;
            watch.seen.add(n.id);
            const h = { id: n.id, title: newsTitle(n), src: n.src, link: n.link, ts: n.ts, word, at: Date.now() };
            watch.hits.unshift(h); fresh++;
            if (fresh <= 3) toast(h);
        });
        if (!fresh) return;
        watch.hits.length = Math.min(watch.hits.length, 200);
        store.set('watchHits', JSON.stringify(watch.hits));
        beep(); renderWatchBtn();
        if (!$('set-overlay').hidden) renderSettings();
    }
    // 어느 탭을 보고 있어도 1분마다 새 기사를 살핀다 (시장·뉴스 탭을 보고 있을 때는 그 탭의 갱신이 이미 살핀다). 서버가 낱말로 걸러 주면 그만큼만 받는다
    async function watchPoll() {
        const words = watchWords();
        if (!SET.watchOn || !words.length || onPage('news') || onPage('market')) return;
        const data = await getJSON('/api/mkt/news?scope=all&q=' + encodeURIComponent(words.join('|')));
        watchScan(data.items);
    }
