    function renderNews() {
        const inCat = catPicker(newsCat), vis = (n) => inCat(n) && sameSide(newsLang, n), list = news.filter(vis);
        const fold = foldNews(news, list, vis, newsOpen), ww = SET.watchOn ? watchWords() : [];
        $('news-count').textContent = `${list.length}건${fold.folded ? ` · ${fold.folded}건 접힘` : ''}`;
        const freshAfter = Date.now() / 1000 - 180;  // 3분 안에 나온 기사는 시간을 강조한다
        const title = (n) => `<span class="ttl" title="${esc(n.title)}">${esc(newsTitle(n))}</span>`;  // 마우스를 올리면 원문
        $('news').innerHTML = fold.rows.map((n) => `<a class="${rowClass(n, fold, freshAfter, ww)}" href="${esc(n.link)}" target="_blank" rel="noopener noreferrer"><span class="ago">${ago(n.ts)}</span><span class="src">${esc(n.src)}</span><span class="ttl" title="${esc(n.title)}">${foldBadge(n, fold)}${esc(newsTitle(n))}</span></a>`).join('')
            || `<div class="empty">${newsLang === 'ko' && newsCat === 'general' ? '이 칸의 국내 기사는 증시·경제, 크립토, 전쟁·외교, 정치 소식만 보여줍니다. 그 밖의 기사는 뉴스 탭에 있습니다' : '해당하는 뉴스가 없습니다'}</div>`;

        // 속보 테이프: 최근 몇 시간 안의 속보를 전부, 새것이 위로 오게 보여준다. 시간이 지나면 저절로 빠진다.
        // 국내는 제목에 속보·1보·긴급 표시가 있는 기사, 해외는 속보 표시가 있거나 실시간 속보 피드(FinancialJuice)의 기사.
        // 여러 매체가 같은 속보를 내므로 제목 앞부분이 같으면 하나만 남긴다
        const heads = [], picks = [];
        const take = (list, count) => {
            for (const n of list) {
                if (count <= 0) break;
                // 같은 속보를 여러 매체가 낸 경우만 거른다. 영어 속보는 "Fed's Powell: ..."처럼 앞부분이 같은 서로 다른 기사가 많아 더 길게 견준다
                const head = n.title.normalize('NFKC').replace(/[^\p{L}\p{N}]/gu, '').slice(0, noSpaceLang(n) ? 14 : 40);
                if (heads.some((h) => h.startsWith(head) || head.startsWith(h))) continue;
                heads.push(head); picks.push(n); count--;
            }
        };
        const cut = Date.now() / 1000 - BRK_HOURS * 3600;
        const isHome = (n) => n.lang === 'ko', isWorld = (n) => n.lang !== 'ko';
        // 이 칸은 증시와 관련된 속보만 보여준다 (2026-10-05): 증시·경제로 분류된 속보, 그리고 시장 속보 전용 피드(FinancialJuice, MarketWatch)의 것.
        // 주제와 관계없는 모든 속보는 뉴스 탭에 있다
        // 국내는 속보 전용 피드(뉴시스)가 지역 행사·협약 소식까지 보내므로, 제목에 속보 표시가 있거나 시장 낱말이 있는 것만 증시 속보로 친다
        const marked = (n) => /속보|[\[(<]\s*(?:[1-9]보|긴급)\s*[\])>]/.test(n.title);
        const flash = newsFlash, mkt = (n) => n.src === 'FinancialJuice' || n.src === 'MarketWatch' || (n.cat === 'market' && (n.lang !== 'ko' || marked(n) || RE_MARKET_WORDS.test(n.title)));
        const all = news.filter((n) => flash(n) && mkt(n));
        take(all.filter((n) => n.ts > cut), Infinity);  // 최근 3시간 안의 속보는 건수 제한 없이 전부
        const found = [picks.filter(isHome).length, picks.filter(isWorld).length];
        // 새 속보가 드문 밤·주말에는 칸이 비지 않게, 3시간 안의 속보가 5건이 안 되는 쪽은 그 전 속보를 5건까지 더 보여준다 (새 속보가 차면 먼저 빠진다).
        // 그래도 2건이 안 되면 그쪽의 최신 증시·경제 기사로 채운다
        [isHome, isWorld].forEach((side) => {
            const left = (min) => min - picks.filter(side).length;
            take(all.filter((n) => side(n) && n.ts <= cut), left(BRK_MIN));
            take(news.filter((n) => side(n) && n.cat === 'market'), left(2));
        });
        const older = picks.filter((n) => flash(n) && n.ts <= cut).length;
        picks.sort((a, b) => b.ts - a.ts);
        const shown = picks.filter((n) => brkSide === 'all' || (brkSide === 'ko') === isHome(n));
        const box = $('breaking'), first = shown.length ? shown[0].id : '', scroll = first === brkTop ? box.scrollTop : 0;  // 새 속보가 맨 위에 오면 처음으로 돌아간다
        brkTop = first;
        $('brk-sub').textContent = `증시 관련만 · 최근 ${BRK_HOURS}시간 국내 ${found[0]}건 · 해외 ${found[1]}건${older ? ` · 그 전 속보 ${older}건 포함` : ''}`;
        box.innerHTML = shown.map((n) => `<a class="brk-row${n.ts > freshAfter ? ' fresh' : ''}" href="${esc(n.link)}" target="_blank" rel="noopener noreferrer"><span class="ago">${hhmm(new Date(n.ts * 1000))}</span>${sideTag(n)}${title(n)}</a>`).join('')
            || '<div class="empty">속보 없음</div>';
        box.scrollTop = scroll;
        renderNewsBar();
    }

