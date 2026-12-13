    function drop(l) { ids(l).concat(['a-' + l.id + '-ln', 'a-' + l.id + '-dot']).forEach((id) => { if (map.getLayer(id)) map.removeLayer(id); }); if (map.getSource('a-' + l.id)) map.removeSource('a-' + l.id); }
    function draw(l, data) {  // 자료(GeoJSON)를 지도에 올린다. 이미 올라가 있으면 자료만 바꾼다
        const id = 'a-' + l.id, src = map.getSource(id);
        if (src) { src.setData(data); return; }
        map.addSource(id, Object.assign({ type: 'geojson', data }, l.cluster ? { cluster: true, clusterRadius: 42, clusterMaxZoom: 10 } : {}));
        const color = colorOf(l), zoomed = (k) => ['interpolate', ['linear'], ['zoom'], 1, 0.45 * k, 6, 0.75 * k, 11, 1.1 * k];
        if (l.kind === 'lines') {  // badge 가 있으면 같은 자료의 점(Point)에 표지를 (예: 쓰나미 구역 선 + 구역마다 예상 높이)
            map.addLayer({ id, type: 'line', source: id, filter: l.badge ? ['!=', ['geometry-type'], 'Point'] : ['all'], layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': color, 'line-width': l.width || 1.2, 'line-opacity': l.opacity || 0.8 } }, 'z-line');
            if (l.badge) badges(l, id + '-lb', id, ['==', ['geometry-type'], 'Point'], color);
            return;
        }
        if (l.kind === 'fill' || l.kind === 'h3' || l.kind === 'daynight') {
            map.addLayer({ id, type: 'fill', source: id, paint: { 'fill-color': l.kind === 'h3' ? ['step', ['get', 'ratio'], '#e6d35c', 0.1, '#ff4444'] : l.kind === 'daynight' ? '#000814' : color, 'fill-opacity': l.opacity || (l.kind === 'daynight' ? 0.38 : 0.3) } }, 'z-fill');
            if (l.kind !== 'daynight') map.addLayer({ id: id + '-ln', type: 'line', source: id, paint: { 'line-color': l.kind === 'h3' ? '#ff8c42' : color, 'line-width': 0.8, 'line-opacity': 0.7 } }, 'z-fill');
            return;
        }
        if (l.cluster) {
            map.addLayer({ id: id + '-cl', type: 'circle', source: id, filter: ['has', 'point_count'], paint: { 'circle-color': l.color || '#ffb000', 'circle-opacity': 0.75, 'circle-radius': ['step', ['get', 'point_count'], 9, 10, 12, 50, 16, 300, 21], 'circle-stroke-color': '#000', 'circle-stroke-width': 1 } });
            map.addLayer({ id: id + '-cn', type: 'symbol', source: id, filter: ['has', 'point_count'], layout: { 'text-field': ['get', 'point_count_abbreviated'], 'text-font': FONT, 'text-size': 11, 'text-allow-overlap': true }, paint: { 'text-color': '#000' } });
        }
        const single = l.cluster ? ['!', ['has', 'point_count']] : ['all'];
        if (l.badge) { map.addLayer({ id: id + '-dot', type: 'circle', source: id, filter: single, paint: { 'circle-color': color, 'circle-radius': 2.2, 'circle-stroke-color': '#000', 'circle-stroke-width': 0.5 } }); badges(l, id, id, single, color); return; }
        if (l.icon) map.addLayer({ id, type: 'symbol', source: id, filter: single, layout: { 'icon-image': 'at-' + l.icon, 'icon-size': zoomed(typeof l.size === 'number' ? l.size : 1), 'icon-rotate': l.rotate ? ['to-number', ['get', l.rotate], 0] : 0,
            'icon-rotation-alignment': 'map', 'icon-allow-overlap': true, 'icon-ignore-placement': true }, paint: { 'icon-color': color, 'icon-opacity': l.opacity || 1, 'icon-halo-color': l.id === 'ships' ? ['case', ['!=', ['coalesce', ['get', 'sanc'], ''], ''], '#ff00ff', '#000'] : '#000', 'icon-halo-width': l.id === 'ships' ? ['case', ['!=', ['coalesce', ['get', 'sanc'], ''], ''], 3, 1] : 1 } });
        else map.addLayer({ id, type: 'circle', source: id, filter: single, minzoom: (!l.view && l.minzoom) || 0, paint: { 'circle-color': color, 'circle-radius': sizeOf(l, 4), 'circle-opacity': l.opacity || 0.85, 'circle-stroke-color': '#000', 'circle-stroke-width': l.quiet ? 0 : 0.6 } });
        const label = l.kind === 'flights' ? 'cs' : l.label;
        if (label) map.addLayer({ id: id + '-lb', type: 'symbol', source: id, filter: single, minzoom: l.kind === 'flights' ? 7 : l.kind === 'sats' ? 3 : l.labelzoom || 0,
            layout: { 'text-field': ['get', label], 'text-font': FONT, 'text-size': 11, 'text-offset': [0, 1.2], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 12 }, paint: { 'text-color': '#e8e8e8', 'text-halo-color': '#000', 'text-halo-width': 1.4 } });
    }
    const points = (cols, rows) => ({ type: 'FeatureCollection', features: rows.map((r, i) => { const p = { _i: i }; for (let k = 2; k < cols.length; k++) p[cols[k]] = r[k]; return { type: 'Feature', geometry: { type: 'Point', coordinates: [r[0], r[1]] }, properties: p }; }) });
