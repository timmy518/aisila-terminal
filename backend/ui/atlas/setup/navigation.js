    function bindAtlasNavigation() {
        el('at-regions').innerHTML = REGIONS.map(([id, name]) => `<button type="button" class="chip" data-region="${id}">${name}</button>`).join('');
        el('at-regions').onclick = (ev) => { const r = ev.target.dataset.region; if (r) setRegion(r); };
        el('at-cats').onclick = (ev) => { const b = ev.target.closest('[data-cat]'); if (b) pickCat(b.dataset.cat); };
        el('at-keys').addEventListener('click', (ev) => { if (ev.target.closest('[data-keyput]')) { const f = el('at-keyform'); keyForm(!f || f.hidden); } });  // 열쇠 넣기 칸 (2026-10-27)
        paintRegion();
        el('at-tabs').innerHTML = TABS.map(([id, name]) => `<button type="button" class="chip${id === tab ? ' on' : ''}" data-tab="${id}">${name}</button>`).join('');
        el('at-tabs').onclick = (ev) => { const t = ev.target.dataset.tab; if (t) showTab(t); };
        el('at-bases').onclick = (ev) => { const b = ev.target.dataset.base; if (b) setBase(b); };
        el('at-globe').onclick = () => setGlobe(!state.globe); el('at-relief').onclick = () => setRelief(!state.relief);
    }
