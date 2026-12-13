    function rsRenderFeed() {
        const news = rs.news, filings = rs.filings, box = $('rs-feed');
        if (rsFeed === 'news') {
            $('rs-feed-sub').textContent = '';
            if (!news) { box.innerHTML = rs.newsErr ? noData : '<div class="empty">불러오는 중...</div>'; return; }
            $('rs-feed-sub').textContent = `${news.items.length}건 · 영어 제목은 번역`;
            box.innerHTML = news.items.map((n) => `<a class="rs-row rs-news" href="${esc(n.link)}" target="_blank" rel="noopener noreferrer"><span class="src">${esc(n.src)}</span>`
                + `<span title="${esc(n.title)}">${esc(!newsOrig && n.ko ? fixTerms(n.ko) : n.title)}</span><span class="r dim">${ago(n.ts)}</span></a>`).join('') || '<div class="empty">뉴스가 없습니다</div>';
            clearTimeout(rsNewsSoon);  // 번역 중이면 잠시 뒤 다시 받아 번역된 제목으로 바꾼다
            if (news.translating) { const mine = rsSeq; rsNewsSoon = setTimeout(() => { if (mine === rsSeq && onPage('research')) getJSON(`/api/mkt/stock/${encodeURIComponent(rsSym)}/news`).then((data) => { if (mine === rsSeq) { rs.news = data; rsRenderFeed(); } }).catch(console.warn); }, 5000); }
        } else {
            if (rsKorean(rsSym)) { rsRenderDart(box); return; }
            if (!filings) { box.innerHTML = rs.filingsErr ? noData : '<div class="empty">불러오는 중...</div>'; return; }
            $('rs-feed-sub').textContent = `${filings.rows.length}건 · 미국 SEC 제출 서류${filings.source === 'sec' ? ' · SEC 직접 조회' : filings.source === 'nasdaq' ? ' · 나스닥 경유' : ''}`;
            box.innerHTML = filings.rows.map((f) => `<${f.link ? `a href="${esc(f.link)}" target="_blank" rel="noopener noreferrer"` : 'div'} class="rs-row rs-filing"><span class="dim">${f.filed.replace(/-/g, '.')}</span><b>${esc(f.form)}</b>`
                + `<span>${[formLabel(f.form), esc(f.note || ''), /^[345](\/A)?$/.test(f.form || '') && f.by ? esc(f.by) : ''].filter(Boolean).join(' · ')}${f.period ? ` <small>대상 기간 ${f.period.replace(/-/g, '.')}</small>` : ''}</span></${f.link ? 'a' : 'div'}>`).join('') || '<div class="empty">공시가 없습니다</div>';
        }
    }

    bindSearch('rs-q', 'rs-suggest', openResearch, true);
    $('rs-target').addEventListener('click', (ev) => { if (ev.target.closest('[data-tr]') && !rs.trBusy) trFetch(); });
    $('rs-info').addEventListener('click', (ev) => { const btn = ev.target.closest('[data-fin]'); if (btn) { rsFin = btn.dataset.fin; store.set('rsFin', rsFin); rsRenderInfo(); } });
