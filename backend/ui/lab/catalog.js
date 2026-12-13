    function renderCatalog() {
        if (!catOpen) return;
        const countries = catalog ? [...new Set(catalog.groups.map((g) => g.country))] : [];
        const rows = (list) => list.map((r) => r.key ? `<button type="button" class="lab-pick" data-key="${esc(r.key)}" data-name="${esc(r.name)}"><span class="t">${esc(r.name)}</span><small>${esc(r.note || (r.freq ? `${r.freq} · ${r.from}~` : r.key))}</small></button>`
            : `<button type="button" class="lab-pick" data-set="${esc(r.dataset)}"><span class="t">${esc(r.name)}</span><small>${esc(r.note || '')} ▸</small></button>`).join('');
        let body;
        if (found) body = `<h4>${esc(found.title)} <button type="button" class="chip" data-a="back">닫기</button></h4>` + (rows(found.rows) || '<div class="empty">찾은 것이 없습니다</div>');
        else if (!catalog) body = '<div class="empty">자료 목록을 불러오는 중...</div>';
        else body = catalog.groups.filter((g) => !catCountry || g.country === catCountry).map((g) => `<h4>${esc(g.country)} · ${esc(g.kind)}</h4>` + rows(g.items)).join('');
        el('lab-catbox').innerHTML = `<div class="lab-bar"><input type="text" id="lab-find" placeholder="이름으로 찾기 (예: samsung, 금리)" style="flex:1" value="${esc(el('lab-find') ? el('lab-find').value : '')}"></div>`
            + `<div class="lab-bar"><input type="text" id="lab-key" placeholder="코드 직접 넣기: fred:GS10, yahoo:^KS11, fin:AAPL/quarterlyTotalRevenue" style="flex:1"><button type="button" class="act" data-a="key">추가</button></div>`
            + `<div class="lab-bar" title="기업 재무: Yahoo가 주는 분기 5개·연 4개까지만 옵니다"><input type="text" id="lab-fin-sym" placeholder="기업 재무: 종목 (AAPL, 005930.KS)" style="width:38%"><select id="lab-fin-item">${FIN_ITEMS.map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select><select id="lab-fin-per"><option value="quarterly">분기</option><option value="annual">연</option></select><button type="button" class="act" data-a="fin">추가</button></div>`
            + `<details class="lab-bar" style="display:block"><summary style="cursor:pointer;color:var(--text-dim);font-size:11px">자료 붙여 넣기 (날짜와 값을 한 줄에 하나씩 — 엑셀에서 두 열을 복사해 붙여도 됩니다)</summary>`
            + `<textarea id="lab-paste" spellcheck="false" placeholder="2026-01-31,123.4&#10;2026-02-28,125.0&#10;(쉼표·탭·공백으로 나눔, 2026-01이나 2026 같은 기간도 됨, 머리글 줄은 건너뜀)" style="width:100%;height:90px;margin-top:4px"></textarea>`
            + `<div class="lab-bar" style="border:0;padding:4px 0 0"><input type="text" id="lab-paste-name" placeholder="자료 이름" style="flex:1"><button type="button" class="act" data-a="paste">자료로 추가</button></div></details>`
            + (msg ? `<div class="lab-bar" style="color:var(--text-down);font-size:11px">${esc(msg)}</div>` : '')
            + `<div class="lab-bar">${[''].concat(countries).map((c) => `<button type="button" class="chip${c === catCountry ? ' on' : ''}" data-country="${esc(c)}">${c || '전체'}</button>`).join('')}</div><div id="lab-cat">${body}</div>`;
    }
    let findTimer = 0;
    function onCatalogInput(ev) {
        if (ev.target.id !== 'lab-find') return;
        clearTimeout(findTimer);
        const q = ev.target.value.trim();
        if (q.length < 2) { if (found) { found = null; renderCatalog(); el('lab-find').focus(); } return; }
        el('lab-cat').innerHTML = '<div class="empty">찾는 중...</div>';
        findTimer = setTimeout(async () => {
            try { const res = await getJSON('/api/mkt/lab/search?q=' + encodeURIComponent(q)); found = { title: `"${q}" 찾은 결과`, rows: res.rows }; } catch (e) { found = { title: '찾기에 실패했습니다', rows: [] }; }
            renderCatalog(); const box = el('lab-find'); box.focus(); box.setSelectionRange(box.value.length, box.value.length);
        }, 450);
    }
    async function onCatalogClick(ev) {
        const key = ev.target.closest('[data-key]'), set = ev.target.closest('[data-set]'), country = ev.target.closest('[data-country]'), act = ev.target.closest('[data-a]');
        if (key) { addData(key.dataset.key, key.dataset.name); renderItems(); }  // 고르기 칸은 그대로 열어 둔다 (찾은 결과도 남겨 이어서 고를 수 있게)
        else if (set) { found = { title: `${set.dataset.set} 불러오는 중...`, rows: [] }; renderCatalog(); try { const res = await getJSON('/api/mkt/lab/dataset?code=' + encodeURIComponent(set.dataset.set)); found = { title: `${set.dataset.set}의 계열 (앞 40개)`, rows: res.rows }; } catch (e) { found = { title: '계열 목록을 받지 못했습니다', rows: [] }; } renderCatalog(); }
        else if (country) { catCountry = country.dataset.country; found = null; renderCatalog(); }
        else if (act && act.dataset.a === 'back') { found = null; renderCatalog(); }
        else if (act && act.dataset.a === 'key') { const k = el('lab-key').value; if (k.trim()) { addData(k); if (!msg) { el('lab-key').value = ''; renderItems(); } } }
        else if (act && act.dataset.a === 'fin') { const sym = el('lab-fin-sym').value.trim().toUpperCase(), item = el('lab-fin-item').value, per = el('lab-fin-per').value; if (!sym) { msg = '종목을 적어 주세요'; return renderCatalog(); } addData(`fin:${sym}/${per}${item}`, `${sym} ${FIN_ITEMS.find((f) => f[0] === item)[1]} (${per === 'annual' ? '연' : '분기'})`); renderItems(); }
        else if (act && act.dataset.a === 'paste') addPasted(el('lab-paste').value, el('lab-paste-name').value.trim());
    }
