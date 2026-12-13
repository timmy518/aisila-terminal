    function initAtlasOverlays() {
        map.addSource('at-pick', { type: 'geojson', data: EMPTY });
        map.addLayer({ id: 'at-trail', type: 'line', source: 'at-pick', filter: ['==', ['geometry-type'], 'LineString'], paint: { 'line-color': '#ffffff', 'line-width': 1.5, 'line-opacity': 0.7, 'line-dasharray': [2, 2] } });
        map.addLayer({ id: 'at-ring', type: 'circle', source: 'at-pick', filter: ['==', ['geometry-type'], 'Point'], paint: { 'circle-radius': 13, 'circle-color': 'rgba(0,0,0,0)', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 } });
        map.addSource('at-zones', { type: 'geojson', data: EMPTY });
        map.addLayer({ id: 'at-zones-fill', type: 'fill', source: 'at-zones', paint: { 'fill-color': '#ffb000', 'fill-opacity': 0.06 } }, 'z-fill');
        map.addLayer({ id: 'at-zones-line', type: 'line', source: 'at-zones', paint: { 'line-color': '#ffb000', 'line-width': 1.2, 'line-dasharray': [3, 2] } }, 'z-line');
        map.addLayer({ id: 'at-zones-name', type: 'symbol', source: 'at-zones', layout: { 'text-field': ['get', 'name'], 'text-font': FONT, 'text-size': 11, 'symbol-placement': 'line', 'text-offset': [0, -0.8] }, paint: { 'text-color': '#ffb000', 'text-halo-color': '#000', 'text-halo-width': 1.4 } });
    }
