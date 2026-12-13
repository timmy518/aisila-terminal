    // 쓰나미 경보·주의보가 새로 나오면(구역이 늘거나 같은 구역이 더 센 종류로 바뀌면) 그 해안 전체가 보이게. 처음 받은 상태는 바탕 — 이미 발령 중인 것으로는 옮기지 않는다
    function tsuZoom() {
        const j = tsunami && tsunami.jma; if (!j) return;
        const keys = new Set((j.key || '').split('|').filter(Boolean));
        if (tsuSeen === null) { tsuSeen = keys; return; }
        const fresh = [...keys].filter((k) => !tsuSeen.has(k)); tsuSeen = keys;
        if (!fresh.length || !j.bbox || !autoOn() || !visible() || !mapShown()) return;
        const warn = j.areas.filter((a) => a.lvl >= 2);
        zoomTo('tsunami', 'tsu:' + j.key, `${j.areas[0].kind} · ${warn.length}구역`, () => map.fitBounds([[j.bbox[0], j.bbox[1]], [j.bbox[2], j.bbox[3]]], { padding: fitPad(), maxZoom: 7, duration: 1500, essential: true }));
    }
    function paintQuakes() {
        const src = map && map.getSource('jq-quakes'); if (!src) return;
        if (!on) { src.setData(EMPTY); return; }  // 7일 진앙 동그라미는 창이 열려 있을 때만
        src.setData({ type: 'FeatureCollection', features: quakes.filter((q) => q.lat != null && hours(q.at) < 168).map((q) => ({ type: 'Feature',
            properties: { eid: q.eid, mag: parseFloat(q.mag) || 0, hours: hours(q.at), color: (shindo(q.maxi) || [0, '#7d7d7d'])[1] }, geometry: { type: 'Point', coordinates: [q.lon, q.lat] } })).reverse() });  // 새것이 위에 그려지게
    }
    // 목록이나 지도 동그라미를 누르면: 그 줄을 펴고, 진앙에 표지를 꽂고, (목록에서 눌렀으면) 지진 창에 가리지 않는 곳으로 지도를 옮긴다.
    // 같은 줄을 다시 누르면 접고 표지를 뗀다.
    function pickQuake(eid, fly) {
        const q = quakes.find((x) => x.eid === eid); if (!q || !on) return;
        openEid = openEid === eid && fly ? '' : eid;
        if (folded) $q('#jq-fold').click();
        renderList();
        const row = $q(`[data-eid="${CSS.escape(eid)}"]`); if (row && !fly) row.scrollIntoView({ block: 'nearest' });
        if (!openEid) { hidePin(); return; }
        showPin(specQuake(q, 'pick'));
        if (fly && q.lat != null) map.flyTo({ center: [q.lon, q.lat], zoom: Math.max(map.getZoom(), 7), offset: freeOffset(), duration: 800 });
    }
