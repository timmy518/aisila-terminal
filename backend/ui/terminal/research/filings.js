    function dartPanel(ownership) {
        const key = ownership ? 'dartOwnership' : 'dartFilings';
        return rs[key] || (rs[key] = { page: 0, rows: [], details: {} });
    }

    async function rsFetchDart(page, ownership = false) {
        const panel = dartPanel(ownership);
        if (panel.busy) return;
        const mine = rsSeq, endpoint = ownership ? 'insider' : 'filings';
        const render = () => ownership ? rsRenderDart($('rs-insider'), true) : rsRenderFeed();
        panel.busy = true; panel.error = false; render();
        try {
            const data = await getJSON(`/api/mkt/stock/${encodeURIComponent(rsSym)}/${endpoint}?page=${page}`);
            if (mine !== rsSeq) return;
            const seen = new Set(panel.rows.map((f) => f.link));
            for (const f of data.rows) {
                if (!seen.has(f.link)) panel.rows.push(f);
                seen.add(f.link);
            }
            Object.assign(panel, { page, pages: data.pages, unmapped: data.unmapped });
        } catch {
            if (mine !== rsSeq) return;
            panel.error = true;
        }
        panel.busy = false; render();
    }

    function ownershipRow(f, detail) {
        const head = `<div class="rs-row rs-insider"><div><b>${esc(f.by)}</b> <small>접수 ${esc(f.filed)}</small><br><a href="${esc(f.link)}" target="_blank" rel="noopener noreferrer">${esc(f.title)} ↗</a></div>`;
        const button = `<button class="chip" type="button" data-receipt="${esc(f.receipt)}" aria-expanded="${!!detail?.open}">${detail?.open ? '접기' : '세부변동'}</button></div>`;
        if (!detail?.open) return head + button;
        const body = detail.busy ? '<div class="empty">세부변동을 불러오는 중...</div>'
            : detail.error ? '<div class="empty">원문 조회에 실패했습니다. 보고서 링크에서 확인할 수 있습니다.</div>'
            : detail.rows.map((r) => `<div class="rs-row rs-insider"><div>${esc(r.reason)}<br><small>변동일 ${esc(r.date || '–')} · ${esc(r.security || '–')}</small></div><div class="r">증감 ${esc(r.change)}<br><small>취득·처분 단가(원) ${esc(r.price || '–')}</small></div></div>`).join('')
                || '<div class="empty">세부변동 표를 불러올 수 없습니다. 보고서 링크에서 확인해 주세요.</div>';
        return head + button + body;
    }

    function rsRenderDart(box, ownership = false) {
        const panel = dartPanel(ownership);
        $(ownership ? 'rs-insider-sub' : 'rs-feed-sub').textContent = (ownership ? 'OpenDART · 임원·주요주주 소유보고 · 최근 1년' : 'OpenDART · 최근 1년') + (panel.page ? ` · ${panel.rows.length}건 표시` : '');
        if (!panel.page && !panel.busy && !panel.error) { rsFetchDart(1, ownership); return; }
        const page = panel.page + 1;
        const action = panel.busy ? '<div class="empty">공시를 불러오는 중...</div>'
            : panel.error ? `<div class="empty">공시를 받지 못했습니다. <button type="button" class="chip" data-dart-page="${page}">다시 시도</button></div>`
            : page <= panel.pages ? `<button type="button" class="chip" data-dart-page="${page}">이전 공시 더 보기</button>` : '';
        const rows = panel.rows.map((f) => ownership ? ownershipRow(f, panel.details[f.receipt])
            : `<a class="rs-row rs-dart" href="${esc(f.link)}" target="_blank" rel="noopener noreferrer"><span class="dim">${esc(f.filed)}</span><span>${esc(f.title)}<small>${esc(f.by)}</small></span></a>`).join('');
        box.innerHTML = rows + action || (panel.unmapped ? '<div class="empty">이 종목코드에 연결된 DART 고유번호가 없습니다.</div>' : '<div class="empty">최근 1년간 접수된 공시가 없습니다.</div>');
    }

