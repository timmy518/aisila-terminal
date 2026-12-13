
    // ---------------------------------------------------------------- 오른쪽: 내 공식, 저장
    function renderMine(box) {
        box.innerHTML = `<div class="lab-form"><div class="desc">직접 만든 공식. <b>이름(입력1, 입력2) = 식</b> 꼴로 쓰면 공식 목록의 "내 공식"에 들어가고, 다른 식 안에서도 부를 수 있습니다.<br>예: <b>증감상관(a, b) = 상관(차분(a), 차분(b))</b></div>`
            + `<textarea id="lab-def" spellcheck="false" placeholder="내지표(x, n) = 이동평균(x, n) / 이동표준편차(x, n)"></textarea><div class="row"><label></label><button type="button" class="act" data-a="def">저장</button></div><div class="msg" id="lab-def-msg"></div></div>`
            + (ws.fns.map((text, i) => `<div class="lab-item"><div class="top"><span class="name" title="${esc(text)}">${esc(text)}</span><button type="button" class="x" data-a="undef" data-i="${i}" title="지우기">✕</button></div></div>`).join('') || '<div class="empty">아직 만든 공식이 없습니다</div>');
    }
    function renderSave(box) {
        const list = saved();
        box.innerHTML = `<div class="lab-form"><div class="desc">지금 작업판(자료·공식·차트 구성·구간 대조·내 공식)을 이름 붙여 저장합니다. 이 브라우저에 저장되며, 다른 기기로 옮기려면 파일로 내보내세요.</div>`
            + `<div class="row"><label>이름</label><input type="text" id="lab-save-name" placeholder="예: 금리 대조"><button type="button" class="act" data-a="save">저장</button></div><div class="row wrap"><button type="button" class="chip" data-a="export">파일로 내보내기</button><button type="button" class="chip" data-a="import">파일 가져오기</button><button type="button" class="chip" data-a="clear" title="지금 작업판을 비운다 (저장해 둔 것은 그대로)">새 작업판</button></div><div class="msg" id="lab-save-msg"></div></div>`
            + (Object.keys(list).map((name) => `<div class="lab-item"><div class="top"><span class="name">${esc(name)}</span><small style="color:var(--text-dim)">자료·공식 ${list[name].items.length}개</small><button type="button" class="chip" data-a="load" data-name="${esc(name)}">불러오기</button><button type="button" class="x" data-a="drop" data-name="${esc(name)}" title="지우기">✕</button></div></div>`).join('') || '<div class="empty">저장한 작업판이 없습니다</div>');
    }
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
