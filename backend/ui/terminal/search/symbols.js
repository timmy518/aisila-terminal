
    // 종목 검색 입력칸. 글자를 치면 후보를 보여주고, 고르거나 Enter를 누르면 onPick(티커)
    function bindSearch(inputId, boxId, onPick, research = false) {
        const input = $(inputId), box = $(boxId);
        let rows = [], at = -1, timer = 0, seq = 0;
        const hide = () => { box.hidden = true; at = -1; };
        const show = () => {
            box.innerHTML = rows.map((r, i) => `<div data-i="${i}" class="${i === at ? 'on' : ''}"><b>${esc(r.sym)}</b><span>${esc(r.ko || r.name)}${r.ko && r.name ? ` <i>${esc(r.name)}</i>` : ''}</span><i>${esc(r.exch)}</i></div>`).join('');
            box.hidden = !rows.length;
        };
        const lookup = (q) => getJSON('/api/mkt/search?q=' + encodeURIComponent(q) + (research ? '&scope=research' : ''));
        const pick = (sym) => { ++seq; clearTimeout(timer); input.value = ''; input.blur(); hide(); rows = []; onPick(sym); };
        input.addEventListener('input', () => {
            clearTimeout(timer);
            const q = input.value.trim(), mine = ++seq;
            rows = []; hide();
            if (!q) return;
            timer = setTimeout(async () => {
                try { const data = await lookup(q); if (mine === seq) { rows = data.rows; at = -1; show(); } }
                catch (err) { console.warn(err); }
            }, 220);
        });
        input.addEventListener('keydown', (ev) => {
            if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') { ev.preventDefault(); if (rows.length) { at = (at + (ev.key === 'ArrowDown' ? 1 : -1) + rows.length) % rows.length; show(); } }
            else if (ev.key === 'Enter') {
                const typed = input.value.trim().toUpperCase();
                if (ev.isComposing || ev.keyCode === 229) return;
                if (at >= 0 && rows[at]) pick(rows[at].sym);
                else if (research && /^[0-9]{6}(?:\.(?:KS|KQ))?$/.test(typed)) pick(typed);
                else if (/^[A-Z^][A-Z0-9.\-]{0,9}$/.test(typed)) pick(typed);  // 티커를 그대로 친 경우
                else if (rows[0]) pick(rows[0].sym);
                else if (research && typed) {
                    clearTimeout(timer);
                    const mine = ++seq;
                    lookup(typed).then((data) => {
                        if (mine === seq && data.rows.length) pick(data.rows[0].sym);
                    }).catch(console.warn);
                }
            } else if (ev.key === 'Escape') { hide(); input.blur(); }
        });
        box.addEventListener('mousedown', (ev) => { const row = ev.target.closest('[data-i]'); if (row) { ev.preventDefault(); pick(rows[Number(row.dataset.i)].sym); } });
        input.addEventListener('blur', () => setTimeout(hide, 150));
    }

