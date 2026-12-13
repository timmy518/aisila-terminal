
    // ---------------------------------------------------------------- 낱말 감시: 등록한 낱말이 든 새 기사를 알린다 (이 브라우저 안에서만, 탭이 열려 있는 동안)
    const watch = { hits: (() => { try { return JSON.parse(store.get('watchHits', '[]')); } catch { return []; } })(), seen: new Set(), audio: null };
    watch.hits.forEach((h) => watch.seen.add(h.id));
    const watchWords = () => String(SET.watchWords || '').split(/[\n,]/).map((w) => w.trim().toLowerCase()).filter((w) => w.length >= 2);
    const watchHit = (n, words) => { const text = `${n.title} ${n.ko || ''} ${n.src}`.toLowerCase(); return words.find((w) => text.includes(w)) || ''; };
    function beep() {
        if (!SET.watchSound) return;
        try {
            if (!watch.audio) watch.audio = new (window.AudioContext || window.webkitAudioContext)();
            const ctx = watch.audio, o = ctx.createOscillator(), g = ctx.createGain();
            o.frequency.value = 880; g.gain.value = 0.08; o.connect(g); g.connect(ctx.destination); o.start();
            g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + 0.25); o.stop(ctx.currentTime + 0.25);
        } catch (err) { /* 소리를 못 내는 환경 */ }
    }
    function renderWatchBtn() {
        const btn = $('btn-watch'), fresh = watch.hits.filter((h) => h.at > Date.now() - 3600000).length;
        btn.hidden = !SET.watchOn; btn.textContent = fresh ? `감시 ${fresh}` : '감시'; btn.classList.toggle('on', fresh > 0);
    }
    function toast(h) {
        const box = $('watch-toast'), el = document.createElement('a');
        el.className = 'watch-item'; el.href = h.link; el.target = '_blank'; el.rel = 'noopener noreferrer';
        el.innerHTML = `<b>${esc(h.word)}</b> <span>${esc(h.src)} · ${ago(h.ts)}</span><br>${esc(h.title)}`;
        box.prepend(el);
        while (box.children.length > 4) box.lastChild.remove();
        setTimeout(() => el.remove(), 15000);
    }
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
