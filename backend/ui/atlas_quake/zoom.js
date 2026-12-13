
    // ---------------------------------------------------------------- 자동 확대 (일본 탭 · 창이 닫혀 있어도)
    function zoomTo(kind, key, text, how) {
        zoomed.set(key, Date.now()); lastZoom = Date.now(); lastZoomText = text; lastZoomKind = kind;
        if (zoomed.size > 200) zoomed.delete(zoomed.keys().next().value);
        try { how(); } catch (e) { /* 지도가 바뀌는 중 */ }
    }
    const zoomByMag = (m) => Math.max(4.8, Math.min(7.2, 8.0 - 0.5 * (parseFloat(m) || 4)));
//     function autoZoom() {
//         if (!visible() || !mapShown() || !autoOn()) return;  // 레이어 목록의 '지진 자동 확대'를 끄면 옮기지 않는다 (알림은 그대로)
//         if (eew) {  // 긴급지진속보: 처음 받았을 때와 경보로 바뀌었을 때 진앙으로
//             const lat = parseFloat(eew.latitude), lon = parseFloat(eew.longitude), key = 'eew:' + eew.report_id, wkey = key + ':warn';
//             if (isFinite(lat) && isFinite(lon)) {
//                 const text = `긴급지진속보 ${eew.alertflg === '警報' ? '(경보)' : '(예보)'} · ${eew.region_name} · M${eew.magunitude}`;
//                 if (!zoomed.has(key)) { eewAt = [lon, lat]; zoomTo('eew', key, text, () => map.flyTo({ center: [lon, lat], zoom: zoomByMag(eew.magunitude), offset: freeOffset(), duration: 1500, essential: true })); autoPin(specEew(eew)); }
//                 else if (eew.alertflg === '警報' && !zoomed.has(wkey)) { zoomTo('eew', wkey, text, () => map.flyTo({ center: [lon, lat], zoom: Math.max(4.8, zoomByMag(eew.magunitude) - 0.5), offset: freeOffset(), duration: 1500, essential: true })); autoPin(specEew(eew)); }
//             }
//         }
//         const ev = shake && shake.event;
//         if (ev && ev.active) {
//             const b = ev.bbox, key = 'shake:' + ev.id, text = `흔들림 감지 · ${pts && ev.top && ev.top[0] ? PREF[pts[ev.top[0][0]][2]] || '' : ''} · 최대 실시간 진도 ${ev.level.toFixed(1)}`;
//             const pl = pin && pin.kind !== 'pick' ? pin.getLngLat() : null;  // 자동으로 꽂은 표지(속보 진앙 등)도 화면에 들게
//             const box2 = [[Math.min(b[0], pl ? pl.lng : 180) - 0.4, Math.min(b[1], pl ? pl.lat : 90) - 0.4], [Math.max(b[2], pl ? pl.lng : -180) + 0.4, Math.max(b[3], pl ? pl.lat : -90) + 0.4]];
//             if (!zoomed.has(key)) {  // 흔들림 감지: 처음 잡혔을 때 흔들리는 관측점이 다 보이게 (긴급지진속보로 이미 옮겼으면 그대로)
//                 follow = { key, n: 0, at: Date.now() };
//                 const sameQuake = eewAt && ev.first && kmBetween(eewAt, ev.first) < 300;  // 같은 지진의 긴급지진속보로 방금 옮겼으면 그대로 (속보의 진앙이 더 정확하다)
//                 if (lastZoomKind === 'eew' && sameQuake && Date.now() - lastZoom < 90000) zoomed.set(key, Date.now());
//                 else { zoomTo('shake', key, text, () => map.fitBounds(box2, { padding: fitPad(), maxZoom: 7.5, duration: 1500, essential: true })); autoPin(specShake(ev)); }
//             } else if (follow && follow.key === key && follow.n < 4 && Date.now() - follow.at > 8000 && userAt < lastZoom) {
//                 // 흔들림이 퍼져 화면 밖으로 나가면 넓혀 따라간다 (8초에 한 번, 4번까지 · 그사이 지도를 직접 만졌으면 따라가지 않는다 · 좁히지는 않는다)
//                 const v = map.getBounds();
//                 if (b[0] < v.getWest() || b[1] < v.getSouth() || b[2] > v.getEast() || b[3] > v.getNorth()) {
//                     follow.n++; follow.at = Date.now(); lastZoom = Date.now();
//                     try { map.fitBounds(box2, { padding: fitPad(), maxZoom: map.getZoom(), duration: 1200, essential: true }); } catch (e) { /* 지도가 바뀌는 중 */ }
//                 }
//             }
//         }
//     }
//     const touched = () => { userAt = Date.now(); };
