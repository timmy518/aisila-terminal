    function bindAtlasSearch() {
        el('at-layers').addEventListener('change', (ev) => { const l = layer(ev.target.dataset.id); if (l) turn(l, ev.target.checked); });
        el('at-q').addEventListener('keydown', (ev) => { if (ev.key === 'Enter') search(ev.target.value.trim()); if (ev.key === 'Escape') el('at-found').hidden = true; });
        el('at-found').onclick = (ev) => { const row = ev.target.closest('[data-i]'); if (row) go(search.hits[Number(row.dataset.i)]); };
        el('at-side').addEventListener('click', sideClick);
    }
