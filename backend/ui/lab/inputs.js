    function addData(key, name) {
        key = key.trim();
        if (!/^[a-z]{2,8}:.+/.test(key)) { msg = "자료 이름은 '소스:코드' 꼴입니다 (예: fred:GS10, yahoo:^KS11)"; renderCatalog(); return; }
        if (ws.items.some((it) => it.key === key)) return;
        const it = { id: nextId(), var: nextVar(), kind: 'data', key, name: name || key, show: true, type: 'line', pane: 1, axis: 'l', color: nextColor() };
        ws.items.push(it); msg = '';
        refresh();
        return fetchSeries(key).then(() => { const s = data.get(key); if (s) { if (it.name === key) it.name = s.name; place(it, s); } refresh(); });
    }
    function addFormula(expr, name) {
        F.parse(expr);  // 문법이 틀리면 여기서 오류가 난다
        if (editing) { const it = ws.items.find((x) => x.id === editing); if (it) { it.expr = expr; if (name) it.name = name; } editing = null; }
        else {
            const it = { id: nextId(), var: nextVar(), kind: 'formula', expr, name: name || expr, show: true, type: 'line', pane: 2, axis: 'l', color: nextColor() };
            ws.items.push(it);
            compute();
            if (F.isSeries(values.get(it.id))) place(it, values.get(it.id));
        }
        refresh();
    }
