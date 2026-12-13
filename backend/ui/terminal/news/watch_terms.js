
    // ---------------------------------------------------------------- 낱말 감시: 등록한 낱말이 든 새 기사를 알린다 (이 브라우저 안에서만, 탭이 열려 있는 동안)
    const watch = { hits: (() => { try { return JSON.parse(store.get('watchHits', '[]')); } catch { return []; } })(), seen: new Set(), audio: null };
    watch.hits.forEach((h) => watch.seen.add(h.id));
    const watchWords = () => String(SET.watchWords || '').split(/[\n,]/).map((w) => w.trim().toLowerCase()).filter((w) => w.length >= 2);
    const watchHit = (n, words) => { const text = `${n.title} ${n.ko || ''} ${n.src}`.toLowerCase(); return words.find((w) => text.includes(w)) || ''; };
