    function renderCount(l) {
        const box = el('at-n-' + l.id), s = live[l.id]; if (!box) return;
        const missing = l.need && !conf.keys[l.need];
        if (!state.on[l.id]) { box.textContent = missing ? l.partial || '열쇠 필요' : ''; return; }
        box.textContent = !s ? '' : [s.count != null ? s.count.toLocaleString('en-US') : '', s.note || (missing && l.partial) || ''].filter(Boolean).join(' · ');
    }
