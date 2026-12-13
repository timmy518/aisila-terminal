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
        else if (act && act.dataset.a === 'retry') return loadCatalog();
        else if (act && act.dataset.a === 'back') { found = null; renderCatalog(); }
        else if (act && act.dataset.a === 'key') { const k = el('lab-key').value; if (k.trim()) { addData(k); if (!msg) { el('lab-key').value = ''; renderItems(); } } }
        else if (act && act.dataset.a === 'fin') { const sym = el('lab-fin-sym').value.trim().toUpperCase(), item = el('lab-fin-item').value, per = el('lab-fin-per').value; if (!sym) { msg = '종목을 적어 주세요'; return renderCatalog(); } addData(`fin:${sym}/${per}${item}`, `${sym} ${FIN_ITEMS.find((f) => f[0] === item)[1]} (${per === 'annual' ? '연' : '분기'})`); renderItems(); }
        else if (act && act.dataset.a === 'paste') addPasted(el('lab-paste').value, el('lab-paste-name').value.trim());
    }
