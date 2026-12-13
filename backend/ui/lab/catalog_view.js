    function renderCatalog() {
        if (!catOpen) return;
        const countries = catalog ? [...new Set(catalog.groups.map((g) => g.country))] : [];
        const rows = (list) => list.map((r) => r.key ? `<button type="button" class="lab-pick" data-key="${esc(r.key)}" data-name="${esc(r.name)}"><span class="t">${esc(r.name)}</span><small>${esc(r.note || (r.freq ? `${r.freq} · ${r.from}~` : r.key))}</small></button>`
            : `<button type="button" class="lab-pick" data-set="${esc(r.dataset)}"><span class="t">${esc(r.name)}</span><small>${esc(r.note || '')} ▸</small></button>`).join('');
        let body;
        if (found) body = `<h4>${esc(found.title)} <button type="button" class="chip" data-a="back">닫기</button></h4>` + (found.pending || found.failed ? '' : rows(found.rows) || '<div class="empty">찾은 것이 없습니다</div>');
        else if (catalogFailed) body = '<div class="empty" role="status">자료 목록을 받지 못했습니다. <button type="button" class="chip" data-a="retry">다시 시도</button></div>';
        else if (!catalog) body = '<div class="empty">자료 목록을 불러오는 중...</div>';
        else body = catalog.groups.filter((g) => !catCountry || g.country === catCountry).map((g) => `<h4>${esc(g.country)} · ${esc(g.kind)}</h4>` + rows(g.items)).join('');
        // Keep editable controls mounted while an asynchronous response updates the list.
        if (!el('lab-cat')) {
            el('lab-catbox').innerHTML = `<div class="lab-bar"><input type="text" id="lab-find" placeholder="이름으로 찾기 (예: samsung, 금리)" style="flex:1"></div>`
                + `<div class="lab-bar"><input type="text" id="lab-key" placeholder="코드 직접 넣기: fred:GS10, yahoo:^KS11, fin:AAPL/quarterlyTotalRevenue" style="flex:1"><button type="button" class="act" data-a="key">추가</button></div>`
                + `<div class="lab-bar" title="기업 재무: Yahoo가 주는 분기 5개·연 4개까지만 옵니다"><input type="text" id="lab-fin-sym" placeholder="기업 재무: 종목 (AAPL, 005930.KS)" style="width:38%"><select id="lab-fin-item">${FIN_ITEMS.map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select><select id="lab-fin-per"><option value="quarterly">분기</option><option value="annual">연</option></select><button type="button" class="act" data-a="fin">추가</button></div>`
                + `<details class="lab-bar" style="display:block"><summary style="cursor:pointer;color:var(--text-dim);font-size:11px">자료 붙여 넣기 (날짜와 값을 한 줄에 하나씩 — 엑셀에서 두 열을 복사해 붙여도 됩니다)</summary>`
                + `<textarea id="lab-paste" spellcheck="false" placeholder="2026-01-31,123.4&#10;2026-02-28,125.0&#10;(쉼표·탭·공백으로 나눔, 2026-01이나 2026 같은 기간도 됨, 머리글 줄은 건너뜀)" style="width:100%;height:90px;margin-top:4px"></textarea>`
                + `<div class="lab-bar" style="border:0;padding:4px 0 0"><input type="text" id="lab-paste-name" placeholder="자료 이름" style="flex:1"><button type="button" class="act" data-a="paste">자료로 추가</button></div></details>`
                + '<div class="lab-bar" id="lab-cat-message" role="status" style="color:var(--text-down);font-size:11px"></div>'
                + '<div class="lab-bar" id="lab-countries"></div><div id="lab-cat"></div>';
        }
        const message = el('lab-cat-message');
        message.textContent = msg;
        message.style.display = msg ? '' : 'none';
        el('lab-countries').innerHTML = [''].concat(countries).map((c) =>
            `<button type="button" class="chip${c === catCountry ? ' on' : ''}" data-country="${esc(c)}">${esc(c || '전체')}</button>`
        ).join('');
        el('lab-cat').innerHTML = body;
    }
