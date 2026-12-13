    function bindAtlasMapEvents() {
        map.on('moveend', () => { const c = map.getCenter(); /* 보던 자리는 전세계 탭의 것만 기억한다 */ if (state.region === 'world') state.view = { center: [+c.lng.toFixed(3), +c.lat.toFixed(3)], zoom: +map.getZoom().toFixed(2) }; save(); clearTimeout(moveTimer); moveTimer = setTimeout(() => tick(true), 500); syncWeather(); });
        map.on('mousemove', hover); map.on('mouseout', () => { el('map-tip').hidden = true; });
        map.on('click', click); map.on('contextmenu', (ev) => spot(ev.lngLat));
        map.on('styleimagemissing', badgeImage);  // 'bdg|…' 표지 그림 (바탕 지도를 바꿔 그림이 지워져도 다시 그린다)
        map.on('error', (ev) => { const m = ev && ev.error && ev.error.message; if (m && !/tile|Failed to fetch|AJAXError|404/i.test(m)) console.warn('[관제]', m); });
    }
