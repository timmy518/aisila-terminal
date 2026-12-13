    function onCompareInput(ev) {
        const t = ev.target, c = ws.compare;
        if (t.dataset.c) { const k = t.dataset.c; c[k] = t.type === 'checkbox' ? t.checked : t.type === 'number' ? Math.max(0, Number(t.value) || 0) : t.value; if (k === 'on' || k === 'unit') { refresh(); } else { compute(); redraw(); renderResults(); renderBar(); save(); } return; }
        if (t.dataset.w) { const w = c.wins[Number(t.dataset.i)]; if (!w) return; w[t.dataset.w] = t.dataset.w === 'shift' ? Number(t.value) : t.value; if (t.dataset.w === 'shift') el(`lab-shift-${t.dataset.i}`).textContent = w.shift; redraw(); renderResults(); save(); }
    }
