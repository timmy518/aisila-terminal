    function openWorkspace(next) {
        ws = Object.assign(blank(), next); ws.compare = Object.assign(blank().compare, next.compare || {}); ws.view = Object.assign(blank().view, next.view || {});
        ws.items.forEach((it) => { if (it.series && F.isSeries(it.series)) data.set(it.key, it.series); });  // 붙여 넣은 자료는 작업판 안에 들어 있다
        editing = null; picked = null;
        refresh();
        Promise.all(ws.items.filter((it) => it.kind === 'data').map((it) => fetchSeries(it.key))).then(refresh);
    }
    function onSideAction(a, t) {
        const c = ws.compare;
        if (a === 'def') { try { const d = F.parseDefinition(el('lab-def').value); ws.fns = ws.fns.filter((x) => { try { return F.parseDefinition(x).name !== d.name; } catch (e) { return false; } }).concat([`${d.name}(${d.params.join(', ')}) = ${d.body}`]); refresh(); } catch (e) { el('lab-def-msg').textContent = e.message; } }
        else if (a === 'undef') { ws.fns.splice(Number(t.dataset.i), 1); refresh(); }
        else if (a === 'save') { const name = el('lab-save-name').value.trim(); if (!name) { el('lab-save-msg').textContent = '이름을 적어 주세요'; return; } const list = saved(); list[name] = ws; localStorage.setItem('labSaved', JSON.stringify(list)); renderSide(); }
        else if (a === 'load') openWorkspace(JSON.parse(JSON.stringify(saved()[t.dataset.name])));
        else if (a === 'drop') { const list = saved(); delete list[t.dataset.name]; localStorage.setItem('labSaved', JSON.stringify(list)); renderSide(); }
        else if (a === 'clear') openWorkspace(blank());
        else if (a === 'export') { const link = document.createElement('a'); link.href = URL.createObjectURL(new Blob([JSON.stringify(ws, null, 1)], { type: 'application/json' })); link.download = `lab-${new Date().toISOString().slice(0, 10)}.json`; link.click(); URL.revokeObjectURL(link.href); }
        else if (a === 'import') { const input = document.createElement('input'); input.type = 'file'; input.accept = '.json,application/json'; input.onchange = () => { const file = input.files[0]; if (file) file.text().then((text) => { try { const next = JSON.parse(text); if (!Array.isArray(next.items)) throw new Error(); openWorkspace(next); } catch (e) { el('lab-save-msg').textContent = '작업판 파일이 아닙니다'; } }); }; input.click(); }
        else if (a === 'win-add') { const s = F.isSeries(cmpSource()) ? cmpSource() : null; c.wins.push({ name: `구간 ${c.wins.length + 1}`, anchor: s && s.t.length ? F.dayText(s.t[Math.max(0, s.t.length - 1 - 260)]) : '', shift: 0, color: COLORS[c.wins.length % COLORS.length] }); refresh(); }
        else if (a === 'win-del') { c.wins.splice(Number(t.dataset.i), 1); refresh(); }
        else if (a === 'best') { compareBest(); refresh(); }
    }
