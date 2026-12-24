
    function renderAllNews() {
        const freshAfter = Date.now() / 1000 - 180, link = (n) => `href="${esc(n.link)}" target="_blank" rel="noopener noreferrer"`;
        const title = (n) => `<span class="ttl" title="${esc(n.title)}">${esc(newsTitle(n))}</span>`, cat = (n) => `<span class="cat">${NW_CAT_NAME[n.cat] || ''}</span>`;
        const inBrkCat = catPicker(nwBrkCat), inCat = catPicker(nwCat);
        // 왼쪽: 속보. 여러 매체가 같은 속보를 내므로 제목 앞부분이 같으면 하나만 남긴다
        const cut = Date.now() / 1000 - Number(nwHours) * 3600, heads = [], brk = [];
        newsAll.forEach((n) => {
            if (n.ts <= cut || !newsFlash(n) || !inBrkCat(n) || !sameSide(nwBrkLang, n)) return;
            const head = n.title.normalize('NFKC').replace(/[^\p{L}\p{N}]/gu, '').slice(0, noSpaceLang(n) ? 14 : 40);
            if (heads.some((h) => h.startsWith(head) || head.startsWith(h))) return;
            heads.push(head); brk.push(n);
        });
        $('nw-brk-sub').textContent = `주제와 관계없이 전부 · 최근 ${nwHours}시간 ${brk.length}건 (국내 ${brk.filter((n) => n.lang === 'ko').length} · 해외 ${brk.filter((n) => n.lang !== 'ko').length})`;
        $('nw-brk').innerHTML = brk.map((n) => `<div class="os-news-line"><a class="brk-row${n.ts > freshAfter ? ' fresh' : ''}" ${link(n)}><span class="ago">${hhmm(new Date(n.ts * 1000))}</span>${sideTag(n)}${cat(n)}${title(n)}</a><button type="button" class="chip" data-os-entry aria-label="이 글의 관련 공개자료">검증</button></div>`).join('')
            || '<div class="empty">이 조건의 속보가 없습니다</div>';
        // 오른쪽: 실시간 뉴스 전체
        const q = nwQuery.trim().toLowerCase(), hit = (n) => !q || n.title.toLowerCase().includes(q) || (n.ko || '').toLowerCase().includes(q) || n.src.toLowerCase().includes(q);
        const vis = (n) => inCat(n) && sameSide(nwLang, n) && hit(n), list = newsAll.filter(vis);
        const shown = foldNews(newsAll, list, vis, nwOpen), ww = SET.watchOn ? watchWords() : [];
        $('nw-count').textContent = `주제와 관계없이 전부 · ${list.length}건${shown.folded ? ` · ${shown.folded}건 접힘` : ''}${q ? ` · "${nwQuery.trim()}" 찾는 중` : ''}`;
        // 줄마다 국내/해외 배지(sideTag) — 속보 칸과 같은 모양. 국내·해외를 골라 봐도 늘 붙인다 (12-08 사용자)
        // 기사가 3,000건까지 오므로 처음에는 앞의 600건만 그리고, 맨 아래 단추로 더 펼친다
        $('nw-list').innerHTML = (shown.rows.slice(0, nwShow).map((n) => `<div class="os-news-line"><a class="${rowClass(n, shown, freshAfter, ww)}" ${link(n)}><span class="ago">${ago(n.ts)}</span>${sideTag(n)}${cat(n)}<span class="src">${esc(n.src)}</span><span class="ttl" title="${esc(n.title)}">${foldBadge(n, shown)}${esc(newsTitle(n))}</span></a><button type="button" class="chip" data-os-entry aria-label="이 글의 관련 공개자료">검증</button></div>`).join('')
            || '<div class="empty">해당하는 뉴스가 없습니다</div>') + (shown.rows.length > nwShow ? `<button type="button" class="chip" id="nw-more" style="display:block;width:100%;padding:6px 0">이전 기사 더 보기 (${shown.rows.length - nwShow}건 남음)</button>`
            : nwFull ? '' : `<button type="button" class="chip" id="nw-full" style="display:block;width:100%;padding:6px 0" title="화면에는 최신 3,000건만 와 있습니다. 서버가 모아 둔 하루치 전부(최대 15,000건)를 받습니다">하루치 전부 받기</button>`);
        $('nw-orig').classList.toggle('on', newsOrig);
    }
