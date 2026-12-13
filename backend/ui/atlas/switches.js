    // 켜기·끄기 칸(kind 'switch', 예: 지진 자동 확대)은 레이어와 따로 '끈 적 있음'만 기억한다 — 기본은 켜짐 (나라 전용 칸이 다른 탭에서 꺼진 것으로 기억되지 않게)
    const swOn = (l) => !(state.off && state.off[l.id]);
    function turn(l, on) {
        if (l.kind === 'switch') { state.off = state.off || {}; if (on) delete state.off[l.id]; else state.off[l.id] = true; save(); return renderLayers(); }
        state.on[l.id] = on; save();
        if (!on) { delete live[l.id]; drop(l); if (l.kind === 'raster' || l.kind === 'radar' || l.kind === 'hillshade') rasterOff(l); if (l.kind === 'countries' && map.getLayer('a-' + l.id)) map.removeLayer('a-' + l.id); if (picked && picked.l === l) pick(null); return renderLayers(); }
        if (l.kind === 'raster') rasterOn(l, l.tiles.map((t) => t.replace('{yesterday}', new Date(Date.now() - 86400000).toISOString().slice(0, 10))), l.maxzoom);
        else if (l.kind === 'hillshade') { dem(); map.addLayer({ id: 'a-' + l.id, type: 'hillshade', source: 'at-dem', paint: { 'hillshade-exaggeration': 0.6, 'hillshade-shadow-color': '#000', 'hillshade-highlight-color': '#bbb' } }, 'z-raster'); }
        else tick(false);
        renderLayers();
    }
    function rasterOn(l, tiles, maxzoom) { rasterOff(l); map.addSource('a-' + l.id, { type: 'raster', tiles, tileSize: 256, maxzoom: maxzoom || 18 }); map.addLayer({ id: 'a-' + l.id, type: 'raster', source: 'a-' + l.id, minzoom: l.minzoom || 0, paint: { 'raster-opacity': l.opacity || 0.8 } }, 'z-raster'); }
    function rasterOff(l) { if (map.getLayer('a-' + l.id)) map.removeLayer('a-' + l.id); if (l.kind !== 'hillshade' && map.getSource('a-' + l.id)) map.removeSource('a-' + l.id); }
    async function paintCountries(l) {  // 나라를 값에 따라 칠한다
        if (!map.getSource('at-lands')) map.addSource('at-lands', { type: 'geojson', data: await (sets.lands = sets.lands || getJSON(API + 'set/countries_poly')) });
        const e = ['match', ['get', 'iso']]; let any = false;
        Object.entries(live[l.id].values).forEach(([iso, v]) => { const c = l.scale ? (l.scale.find(([max]) => max == null || v[l.value] < max) || [])[1] : l.colors[String(v[l.value])]; if (c) { e.push(iso, c); any = true; } });
        e.push('rgba(0,0,0,0)');
        if (!state.on[l.id]) return;
        if (map.getLayer('a-' + l.id)) map.setPaintProperty('a-' + l.id, 'fill-color', any ? e : 'rgba(0,0,0,0)');
        else map.addLayer({ id: 'a-' + l.id, type: 'fill', source: 'at-lands', paint: { 'fill-color': any ? e : 'rgba(0,0,0,0)', 'fill-opacity': l.opacity || 0.25 } }, 'z-fill');
    }
