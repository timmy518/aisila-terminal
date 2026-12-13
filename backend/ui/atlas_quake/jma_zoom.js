    function jmaZoom() {  // 기상청 새 지진 정보 (진원이 일본 둘레, 처음 본 것): 다른 자동 확대 뒤 5분이 지났으면 진앙으로
        if (!quakes.length) return;
        if (jmaSeen === null) { jmaSeen = new Set(quakes.map((q) => q.eid)); return; }  // 처음 받은 목록은 바탕 — 지난 지진으로는 옮기지 않는다
        quakes.forEach((q) => {
            if (q.lat == null || jmaSeen.has(q.eid)) return;
            jmaSeen.add(q.eid);
//             // 같은 지진으로 속보·흔들림 표지를 꽂아 둔 뒤면(300km 안, 15분 안) 지도는 그대로 두고 표지만 기상청 진앙으로 바꾼다
//             if (pin && (pin.kind === 'eew' || pin.kind === 'shake') && Date.now() - pin.at < 900000 && kmBetween(pin.getLngLat().toArray(), [q.lon, q.lat]) < 300) { autoPin(specQuake(q, 'jma'), q.eid); return; }
            if (!autoOn()) return;
            const inside = q.lon >= JAPAN[0] && q.lat >= JAPAN[1] && q.lon <= JAPAN[2] && q.lat <= JAPAN[3];
            if (!inside || !visible() || !mapShown() || Date.now() - lastZoom < JMA_AFTER_ZOOM_S * 1000) return;
            zoomTo('jma', 'jma:' + q.eid, `기상청 지진 정보 · ${q.anm || ''}${q.mag ? ' · M' + q.mag : ''} · 최대 진도 ${shindoText(q.maxi)}`,
                () => map.flyTo({ center: [q.lon, q.lat], zoom: zoomByMag(q.mag), offset: freeOffset(), duration: 1500, essential: true }));
            autoPin(specQuake(q, 'jma'), q.eid);
        });
    }
