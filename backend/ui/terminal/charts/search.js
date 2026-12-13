
    // 풀이로 못 찾은 이름을 서버 검색(주식·펀드·지수·선물·환율·크립토, 국내 종목은 한글 이름)으로 찾는다. 없으면 null
    async function findSymbol(text, tried) {
        const q = text.replace(/^[A-Za-z_0-9]{2,12}:/, '').replace(/!/g, '').trim();
        try {
            const data = await getJSON('/api/mkt/search?scope=all&q=' + encodeURIComponent(q)), used = new Set(tried.map((x) => x.sym)), hit = data.rows.find((r) => !used.has(r.sym));
            return hit ? hit.sym : null;
        } catch (err) { return null; }
    }

    // 차트 칸의 종목 입력: 치는 대로 후보를 보여준다 (우리 별칭 + 서버 검색). 고르거나 Enter를 누르면 pick(이름)
    const cellSuggest = document.body.appendChild(document.createElement('div'));
    cellSuggest.className = 'sym-suggest'; cellSuggest.hidden = true; cellSuggest.style.cssText = 'position:fixed;width:440px';
    function aliasRows(q) {
        const key = flatName(q), rows = [];
        ALIAS_LIST.forEach(([sym, label, names]) => { if (names.some((n) => flatName(n).includes(key)) || flatName(label).includes(key)) rows.push({ sym, ko: label, name: '', exch: '', type: '' }); });
        PERP_FEED.forEach(([names, , , label]) => { if (names.concat(label, '무기한').some((n) => flatName(n).includes(key))) rows.push({ sym: label + ' 무기한', ko: label + ' 무기한 선물 (실시간 · 24시간)', name: '', exch: '', type: '' }); });
        return rows.slice(0, 8);
    }
    function bindCellSearch(input, pick) {
        let rows = [], at = -1, timer = 0, seq = 0;
        const hide = () => { cellSuggest.hidden = true; at = -1; };
        const choose = (sym) => { hide(); input.blur(); pick(sym); };
        const show = () => {
            const r = input.getBoundingClientRect();
            cellSuggest.style.left = Math.max(4, Math.min(r.left, innerWidth - 448)) + 'px'; cellSuggest.style.top = r.bottom + 2 + 'px';
            cellSuggest.innerHTML = rows.map((x, i) => `<div data-i="${i}" class="${i === at ? 'on' : ''}"><b>${esc(x.sym)}</b><span>${esc(x.ko || x.name)}${x.ko && x.name && x.ko !== x.name ? ` <i>${esc(x.name)}</i>` : ''}</span><i>${esc([x.exch, TYPE_KO[x.type] || ''].filter(Boolean).join(' · '))}</i></div>`).join('');
            cellSuggest.hidden = !rows.length;
            cellSuggest.onmousedown = (ev) => { const row = ev.target.closest('[data-i]'); if (row) { ev.preventDefault(); choose(rows[+row.dataset.i].sym); } };
        };
        const hints = () => { rows = CHART_HINTS.map(([sym, ko]) => ({ sym, ko, name: '', exch: '', type: '' })); at = -1; show(); };
        input.addEventListener('input', () => {
            clearTimeout(timer);
            const q = input.value.trim(), mine = ++seq;
            if (!q) return hints();
            const local = aliasRows(q);
            rows = local; at = -1; show();
            timer = setTimeout(async () => {
                try {
                    const data = await getJSON('/api/mkt/search?scope=all&q=' + encodeURIComponent(q));
                    if (mine !== seq) return;
                    const have = new Set(local.map((x) => x.sym));
                    rows = local.concat(data.rows.filter((x) => !have.has(x.sym))).slice(0, 16); show();
                } catch (err) { /* 후보 없이도 Enter로 바꿀 수 있다 */ }
            }, 220);
        });
        input.addEventListener('keydown', (ev) => {
            ev.stopPropagation();  // 화살표 키로 탭이 넘어가지 않게
            if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); if (rows.length) { at = (at + (ev.key === 'ArrowDown' ? 1 : -1) + rows.length) % rows.length; show(); } }
            else if (ev.key === 'Enter') { const typed = input.value.trim(); if (at >= 0 && rows[at]) choose(rows[at].sym); else if (typed) choose(typed); }
            else if (ev.key === 'Escape') { hide(); input.blur(); }
        });
        input.addEventListener('focus', () => { input.select(); hints(); });
        input.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== input) { hide(); input.value = input.defaultValue; } }, 160));  // 고르지 않고 벗어나면 원래 이름으로
    }
