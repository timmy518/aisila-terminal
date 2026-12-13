    // items: 새것부터. 묶음의 대표는 가장 새 기사. 나머지에는 gHead(대표), 대표에는 gMembers(나머지)를 붙인다. 목록 길이·번역 수가 같으면 다시 계산하지 않는다
    function groupNews(items) {
        let ko = 0; for (const n of items) if (n.ko) ko++;
        const key = items.length + ':' + ko;
        if (items._grouped === key) return;
        items._grouped = key;
        items.forEach((n) => { n.gHead = null; n.gMembers = null; });
        const heads = [], postS = new Map(), postK = new Map();  // 낱말 → 그 낱말을 가진 대표 번호들 (원문·한국어 따로) — 모든 대표와 견주지 않고 겹치는 낱말이 있는 대표만
        let start = 0;
        const put = (post, x, i) => { const a = post.get(x); if (a) a.push(i); else post.set(x, [i]); };
        const best = (post, g, n, sameLang) => {
            const hits = new Map();
            for (const x of g) { const a = post.get(x); if (a) for (const i of a) if (i >= start) hits.set(i, (hits.get(i) || 0) + 1); }
            let bi = -1, bs = 0;
            for (const [i, both] of hits) {
                const h = heads[i], hg = sameLang ? h.g : h.k;
                if (sameLang && h.n.lang !== n.lang) continue;
                if (Math.abs(hg.size - g.size) > Math.max(hg.size, g.size) * 0.6) continue;
                const s = both / (hg.size + g.size - both);
                if (s > bs) { bs = s; bi = i; }
            }
            return [bi, bs];
        };
        items.forEach((n) => {
            while (start < heads.length && heads[start].n.ts - n.ts > 6 * 3600) start++;  // 새것부터 보므로 6시간 넘게 앞선 대표는 더는 견주지 않는다
            const g = grams(n), k = kgrams(n);
            let [bi, bs] = g.size ? best(postS, g, n, true) : [-1, 0];
            if (bs < 0.5) { bi = -1; bs = 0; }
            if (k) { const [ki, ks] = best(postK, k, n, false); if (ks >= 0.5 && ks > bs) { bi = ki; bs = ks; } }
            if (bi >= 0) { const h = heads[bi].n; n.gHead = h; (h.gMembers = h.gMembers || []).push(n); return; }
            const i = heads.length;
            heads.push({ n, g, k });
            for (const x of g) put(postS, x, i);
            if (k) for (const x of k) put(postK, x, i);
        });
    }
