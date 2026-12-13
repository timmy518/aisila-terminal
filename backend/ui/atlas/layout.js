    function build() {
        const box = regionOf(state.region)[2];  // 대한민국·일본 탭으로 열면 그 나라 전체가 보이게 시작한다
        map = new maplibregl.Map(Object.assign({ container: 'at-map', style: 'https://tiles.openfreemap.org/styles/dark', keyboard: false, maxPitch: 75, attributionControl: { compact: true } },
            box ? { bounds: box, fitBoundsOptions: { padding: fitPad() } } : { center: state.view.center, zoom: state.view.zoom }));
        map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'bottom-right');
        map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');
        map.on('load', () => {
            worldLayers = map.getStyle().layers.map((l) => ({ id: l.id, vis: (l.layout && l.layout.visibility) || 'visible' }));
            ['z-base', 'z-raster', 'z-fill', 'z-line'].forEach((id) => map.addLayer({ id, type: 'background', paint: { 'background-opacity': 0 } }));  // 겹치는 차례를 지키는 자리표: 바탕 그림 < 겹침 그림 < 면 < 선 < 점
            map.getStyle().layers.filter((l) => l.type === 'symbol').forEach((l) => {  // 지명은 바탕 그림(위성 사진 등) 위에 보이게 올리고, 한글 이름이 있으면 한글로
                map.moveLayer(l.id, 'z-raster');
                if (l.layout && l.layout['text-field'] && JSON.stringify(l.layout['text-field']).includes('name')) map.setLayoutProperty(l.id, 'text-field', ['coalesce', ['get', 'name:ko'], ['get', 'name_ko'], ['get', 'name:latin'], ['get', 'name']]);
            });
            icons();
            map.addSource('at-pick', { type: 'geojson', data: EMPTY });
            map.addLayer({ id: 'at-trail', type: 'line', source: 'at-pick', filter: ['==', ['geometry-type'], 'LineString'], paint: { 'line-color': '#ffffff', 'line-width': 1.5, 'line-opacity': 0.7, 'line-dasharray': [2, 2] } });
            map.addLayer({ id: 'at-ring', type: 'circle', source: 'at-pick', filter: ['==', ['geometry-type'], 'Point'], paint: { 'circle-radius': 13, 'circle-color': 'rgba(0,0,0,0)', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 } });
            map.addSource('at-zones', { type: 'geojson', data: EMPTY });
            map.addLayer({ id: 'at-zones-fill', type: 'fill', source: 'at-zones', paint: { 'fill-color': '#ffb000', 'fill-opacity': 0.06 } }, 'z-fill');
            map.addLayer({ id: 'at-zones-line', type: 'line', source: 'at-zones', paint: { 'line-color': '#ffb000', 'line-width': 1.2, 'line-dasharray': [3, 2] } }, 'z-line');
            map.addLayer({ id: 'at-zones-name', type: 'symbol', source: 'at-zones', layout: { 'text-field': ['get', 'name'], 'text-font': FONT, 'text-size': 11, 'symbol-placement': 'line', 'text-offset': [0, -0.8] }, paint: { 'text-color': '#ffb000', 'text-halo-color': '#000', 'text-halo-width': 1.4 } });
            booted = true; drawZones();
            applyRegion(false, true); setRelief(state.relief);
            // 이전 버전에서 다른 화면을 열면서 잠시 꺼 둔 레이어만 복원한다.
            if (Array.isArray(state.nsHold)) {
                for (const id of state.nsHold) {
                    const l = layer(id);
                    if (l && allowed(l)) state.on[id] = true;
                }
            }
            delete state.nsHold;
            delete state.epiTab;
            for (const selected of [state.on, ...Object.values(state.sel)]) {
                if (selected) delete selected.outbreaks;
            }
            save();
            conf.layers.forEach((l) => { if (state.on[l.id]) turn(l, true); });
            renderLayers();
        });
        map.on('moveend', () => { const c = map.getCenter(); /* 보던 자리는 전세계 탭의 것만 기억한다 */ if (state.region === 'world') state.view = { center: [+c.lng.toFixed(3), +c.lat.toFixed(3)], zoom: +map.getZoom().toFixed(2) }; save(); clearTimeout(moveTimer); moveTimer = setTimeout(() => tick(true), 500); syncWeather(); });
        map.on('mousemove', hover); map.on('mouseout', () => { el('map-tip').hidden = true; });
        map.on('click', click); map.on('contextmenu', (ev) => spot(ev.lngLat));
        map.on('styleimagemissing', badgeImage);  // 'bdg|…' 표지 그림 (바탕 지도를 바꿔 그림이 지워져도 다시 그린다)
        map.on('error', (ev) => { const m = ev && ev.error && ev.error.message; if (m && !/tile|Failed to fetch|AJAXError|404/i.test(m)) console.warn('[관제]', m); });
        el('at-regions').innerHTML = REGIONS.map(([id, name]) => `<button type="button" class="chip" data-region="${id}">${name}</button>`).join('');
        el('at-regions').onclick = (ev) => { const r = ev.target.dataset.region; if (r) setRegion(r); };
        el('at-cats').onclick = (ev) => { const b = ev.target.closest('[data-cat]'); if (b) pickCat(b.dataset.cat); };
        el('at-keys').addEventListener('click', (ev) => { if (ev.target.closest('[data-keyput]')) { const f = el('at-keyform'); keyForm(!f || f.hidden); } });  // 열쇠 넣기 칸 (2026-10-27)
        paintRegion();
        el('at-tabs').innerHTML = TABS.map(([id, name]) => `<button type="button" class="chip${id === tab ? ' on' : ''}" data-tab="${id}">${name}</button>`).join('');
        el('at-tabs').onclick = (ev) => { const t = ev.target.dataset.tab; if (t) showTab(t); };
        el('at-bases').onclick = (ev) => { const b = ev.target.dataset.base; if (b) setBase(b); };
        el('at-globe').onclick = () => setGlobe(!state.globe); el('at-relief').onclick = () => setRelief(!state.relief);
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
