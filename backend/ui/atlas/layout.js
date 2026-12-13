    function build() {
        createAtlasMap();
        map.on('load', () => {
            initAtlasBase();
            initAtlasOverlays();
            booted = true; drawZones();
            applyRegion(false, true); setRelief(state.relief);
            restoreAtlasLayers();
        });
        bindAtlasMapEvents();
        bindAtlasNavigation();
        el('at-wx').innerHTML = WINDY.map(([id, name]) => `<option value="${id}">${name}</option>`).join(''); el('at-wx').onchange = (ev) => setWeather(ev.target.value);
        el('at-boats').onclick = () => globeView(true, 'boats:vf'); el('at-ns').onclick = () => globeView(true, NULLSCHOOL.some((n) => n[0] === globeView.path) ? globeView.path : NULLSCHOOL[0][0]); el('at-ns-bar').onclick = (ev) => { const v = ev.target.dataset.ns; if (v === 'close') globeView(false); else if (v) globeView(true, v); };
        map.on('movestart', () => { if (wxKind) el('at-wx-frame').style.opacity = 0; });
        el('at-layers').addEventListener('change', (ev) => { const l = layer(ev.target.dataset.id); if (l) turn(l, ev.target.checked); });
        el('at-q').addEventListener('keydown', (ev) => { if (ev.key === 'Enter') search(ev.target.value.trim()); if (ev.key === 'Escape') el('at-found').hidden = true; });
        el('at-found').onclick = (ev) => { const row = ev.target.closest('[data-i]'); if (row) go(search.hits[Number(row.dataset.i)]); };
        el('at-side').addEventListener('click', sideClick);
        setInterval(() => tick(false), 1000);
        el('at-tour').onclick = () => setTour(!state.tour); el('at-tour').classList.toggle('on', !!state.tour);
        el('at-kma').onclick = () => kmaLab(el('at-kma-box').hidden);
        el('at-quake').onclick = () => quakeView(!el('at-quake').classList.contains('on'));
        ['mousedown', 'touchstart', 'wheel'].forEach((name) => map.on(name, () => { tour.hold = Date.now() + 60000; }));  // 지도를 직접 만지면 순회를 1분 멈춘다 (순회가 지도를 옮기는 것은 이 사건들을 내지 않는다)
        setInterval(tourTick, 1000);
        renderLayers(); renderSide();
    }
