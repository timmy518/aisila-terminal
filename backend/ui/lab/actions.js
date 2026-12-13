    function onItems(ev) {
        const row = ev.target.closest('.lab-item'), a = ev.target.dataset.a;
        if (!row || !a) return;
        const it = ws.items.find((x) => x.id === Number(row.dataset.id));
        if (!it) return;
        if (ev.type === 'click') {
            if (a === 'del') { ws.items = ws.items.filter((x) => x !== it); if (editing === it.id) editing = null; }
            else if (a === 'color') it.color = COLORS[(COLORS.indexOf(it.color) + 1) % COLORS.length];
            else if (a === 'retry') { failed.delete(it.key); refresh(); fetchSeries(it.key).then(() => { if (data.has(it.key)) place(it, data.get(it.key)); refresh(); }); return; }
            else if (a === 'edit') { editing = it.id; side = 'formula'; picked = null; renderSideTabs(); renderSide(); const box = el('lab-expr'); if (box) { box.value = it.expr; el('lab-expr-name').value = it.name; box.focus(); } return; }
            else return;
        } else {
            if (a === 'show') it.show = ev.target.checked; else if (a === 'type') it.type = ev.target.value; else if (a === 'candle') it.candle = ev.target.value; else if (a === 'pane') moveToPane(it, Number(ev.target.value)); else if (a === 'axis') it.axis = ev.target.value; else return;
        }
        refresh();
    }
