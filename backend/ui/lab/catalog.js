    let findTimer = 0, catalogQuery = 0;

    function resetSearch() {
        clearTimeout(findTimer);
        found = null;
        return ++catalogQuery;
    }

    async function searchCatalog(ticket, url, title, failure) {
        try {
            const res = await getJSON(url);
            if (ticket !== catalogQuery) return;
            if (!Array.isArray(res?.rows)) throw new Error('Invalid result');
            found = { title, rows: res.rows };
        } catch {
            if (ticket !== catalogQuery) return;
            found = { title: failure, rows: [], failed: true };
        }
        renderCatalog();
    }

    function onCatalogInput(ev) {
        if (ev.target.id !== 'lab-find') return;
        const ticket = resetSearch();
        const q = ev.target.value.trim();
        if (q.length < 2) return renderCatalog();
        found = { title: '찾는 중...', rows: [], pending: true };
        renderCatalog();
        findTimer = setTimeout(() => searchCatalog(ticket,
            '/api/mkt/lab/search?q=' + encodeURIComponent(q), `"${q}" 찾은 결과`, '찾기에 실패했습니다'), 450);
    }

    async function onCatalogClick(ev) {
        const key = ev.target.closest('[data-key]'), set = ev.target.closest('[data-set]'), country = ev.target.closest('[data-country]'), act = ev.target.closest('[data-a]');
        if (key) { addData(key.dataset.key, key.dataset.name); renderItems(); }  // 고르기 칸은 그대로 열어 둔다 (찾은 결과도 남겨 이어서 고를 수 있게)
        else if (set) {
            const code = set.dataset.set, ticket = resetSearch();
            found = { title: `${code} 불러오는 중...`, rows: [], pending: true };
            renderCatalog();
            return searchCatalog(ticket, '/api/mkt/lab/dataset?code=' + encodeURIComponent(code),
                `${code}의 계열 (앞 40개)`, '계열 목록을 받지 못했습니다');
        }
        else if (country) { catCountry = country.dataset.country; resetSearch(); renderCatalog(); }
        else if (act && act.dataset.a === 'retry') return loadCatalog();
        else if (act && act.dataset.a === 'back') { resetSearch(); renderCatalog(); }
        else if (act && act.dataset.a === 'key') { const k = el('lab-key').value; if (k.trim()) { addData(k); if (!msg) { el('lab-key').value = ''; renderItems(); } } }
        else if (act && act.dataset.a === 'fin') { const sym = el('lab-fin-sym').value.trim().toUpperCase(), item = el('lab-fin-item').value, per = el('lab-fin-per').value; if (!sym) { msg = '종목을 적어 주세요'; return renderCatalog(); } addData(`fin:${sym}/${per}${item}`, `${sym} ${FIN_ITEMS.find((f) => f[0] === item)[1]} (${per === 'annual' ? '연' : '분기'})`); renderItems(); }
        else if (act && act.dataset.a === 'paste') addPasted(el('lab-paste').value, el('lab-paste-name').value.trim());
    }
