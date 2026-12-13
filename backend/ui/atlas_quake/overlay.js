    // 우리 층은 늘 맨 위에, 보이게: 관제 화면이 바탕 지도를 다시 깔거나(그 아래로 밀림) 나라 탭에서 전세계 지도의 층을 숨길 때(지도가 늦게 뜨면 우리 층도 그 목록에 든다) 휩쓸리지 않게
    function lift() {
        OURS.forEach((id) => { if (map.getLayer(id) && map.getLayoutProperty(id, 'visibility') === 'none') map.setLayoutProperty(id, 'visibility', 'visible'); });
        const ids = map.getStyle().layers.map((l) => l.id);
        if (ids.slice(-OURS.length).join() !== OURS.join()) OURS.forEach((id) => { if (map.getLayer(id)) map.moveLayer(id); });
    }
    function paintAll() { paintQuakes(); }
//     function ring(lon, lat, km) {
//         const pts2 = [], k = Math.cos(lat * Math.PI / 180);
//         for (let i = 0; i <= 72; i++) { const a = i / 72 * 2 * Math.PI; pts2.push([lon + km / (111.32 * k) * Math.sin(a), lat + km / 111.32 * Math.cos(a)]); }
//         return pts2;
//     }
//     function paintEew() {
//         const src = map && map.getSource('jq-eew'); if (!src) return;
//         if (!eew || !now) { src.setData(EMPTY); return; }
//         const lat = parseFloat(eew.latitude), lon = parseFloat(eew.longitude), depth = parseFloat(eew.depth) || 10, sec = (jst(now) - jst(eew.origin_time)) / 1000;
//         if (!isFinite(lat) || !isFinite(lon)) { src.setData(EMPTY); return; }
//         const feats = [{ type: 'Feature', properties: { kind: 'epi' }, geometry: { type: 'Point', coordinates: [lon, lat] } }];
//         [['P', VP], ['S', VS]].forEach(([kind, v]) => { const r2 = (v * sec) ** 2 - depth ** 2; if (r2 > 0) feats.push({ type: 'Feature', properties: { kind }, geometry: { type: 'Polygon', coordinates: [ring(lon, lat, Math.sqrt(r2))] } }); });
//         src.setData({ type: 'FeatureCollection', features: feats });
//     }
//     // 관측점 점: 창이 열려 있으면 늘(진도 1 이상 + 오르는 곳), 닫혀 있으면 흔들림이 감지된 동안과 그친 뒤 SHAKE_SHOW_S초만
//     function paintPts() {
//         const src = map && map.getSource('jq-pts'); if (!src) return;
//         if (!shake || !pts || !(on || eventFresh())) { src.setData(EMPTY); return; }
//         const rising = new Set(shake.rising || []);
//         src.setData({ type: 'FeatureCollection', features: (shake.pts || []).filter(([i]) => pts[i]).sort((a, b) => a[1] - b[1]).map(([i, v]) => ({ type: 'Feature',
//             properties: { v, r: rising.has(i) ? 1 : 0, color: (SHINDO[rtClass(v)] || SHINDO[0])[1], t: (SHINDO[rtClass(v)] || SHINDO[0])[0] }, geometry: { type: 'Point', coordinates: [pts[i][5], pts[i][4]] } })) });  // 센 곳이 위에 그려지게
//     }
