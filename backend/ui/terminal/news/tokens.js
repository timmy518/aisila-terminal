    const grams = (n) => {
        const t = stripTail(n).normalize('NFKC').toLowerCase().replace(HEADTAG, ' ');
        if (noSpaceLang(n)) { const s = t.replace(/[^\p{L}\p{N}]/gu, ''), out = new Set(); for (let i = 0; i + 1 < s.length; i++) out.add(s.slice(i, i + 2)); return out; }
        let words = t.replace(/[^\p{L}\p{N} ]/gu, ' ').split(/\s+/).filter((w) => (w.length >= 3 || /^\d+$/.test(w)) && !NEWS_STOP.has(w));
        if (INFLECT.has(n.lang)) words = words.map((w) => (/^\d+$/.test(w) ? w : w.slice(0, 5)));
        return new Set(words);
    };
    const KO_STOP = new Set('밝혀 발표 관련 위해 대한 통해 이후 가운데 따르면 등 및 것 수 더 첫 또 새 중 전 후 측 씨 대 제'.split(' '));
    const kgrams = (n) => {  // 한국어로 읽은 제목(국내 기사는 원문, 해외는 번역)의 두 글자 묶음 — 4개 미만이면 쓰지 않는다
        const text = n.lang === 'ko' ? n.title : n.ko;
        if (!text) return null;
        const out = new Set();
        for (const w of text.normalize('NFKC').replace(HEADTAG, ' ').match(/[가-힣]+|[A-Za-z]+|\d+(?:[.,]\d+)?/g) || []) {
            if (KO_STOP.has(w)) continue;
            if (/^[가-힣]/.test(w)) { if (w.length === 1) out.add(w); for (let i = 0; i + 1 < w.length; i++) out.add(w.slice(i, i + 2)); }
            else out.add(w.toLowerCase());
        }
        return out.size >= 4 ? out : null;
    };
    const jaccard = (a, b) => { if (!a.size || !b.size) return 0; let both = 0; for (const x of a) if (b.has(x)) both++; return both / (a.size + b.size - both); };
