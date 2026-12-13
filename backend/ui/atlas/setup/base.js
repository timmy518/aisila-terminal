    function initAtlasBase() {
        worldLayers = map.getStyle().layers.map((l) => ({ id: l.id, vis: (l.layout && l.layout.visibility) || 'visible' }));
        ['z-base', 'z-raster', 'z-fill', 'z-line'].forEach((id) => map.addLayer({ id, type: 'background', paint: { 'background-opacity': 0 } }));  // 겹치는 차례를 지키는 자리표: 바탕 그림 < 겹침 그림 < 면 < 선 < 점
        map.getStyle().layers.filter((l) => l.type === 'symbol').forEach((l) => {  // 지명은 바탕 그림(위성 사진 등) 위에 보이게 올리고, 한글 이름이 있으면 한글로
            map.moveLayer(l.id, 'z-raster');
            if (l.layout && l.layout['text-field'] && JSON.stringify(l.layout['text-field']).includes('name')) map.setLayoutProperty(l.id, 'text-field', ['coalesce', ['get', 'name:ko'], ['get', 'name_ko'], ['get', 'name:latin'], ['get', 'name']]);
        });
        icons();
    }
