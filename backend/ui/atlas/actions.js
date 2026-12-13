    function sideClick(ev) {
        tour.hold = Date.now() + 60000;  // 옆 칸을 누르는 동안에는 순회를 멈춘다
        const a = ev.target.dataset.a;
        const camBtn = ev.target.closest('[data-cam]'); if (camBtn) return playCam(Number(camBtn.dataset.cam));
        if (a === 'close') return pick(null);
        if (a === 'zoom' && picked) return map.flyTo({ center: picked.at, zoom: Math.max(map.getZoom() + 2, 9) });
        if (a === 'follow' && picked) { picked.follow = !picked.follow; ev.target.classList.toggle('on', picked.follow); if (picked.follow) map.easeTo({ center: picked.at }); return; }
        if (a === 'weather' && picked) return weather(picked.at, ev.target);
        if (a === 'country') return openCountry(ev.target.dataset.iso);
        if (a === 'zone' && picked) return addZone(picked.at, String(picked.q[picked.l.title || 'name'] || picked.q.cs || '관심 구역'), Number(ev.target.dataset.km));
        if (a === 'zone-del') { state.zones = state.zones.filter((z) => z.id !== ev.target.dataset.id); save(); drawZones(); return renderSide(); }
        if (a === 'zone-all') { const z = state.zones.find((x) => x.id === ev.target.dataset.id); if (z) { z.all = !z.all; save(); renderSide(); } return; }
        if (a === 'alerts-clear') { state.alerts = []; save(); return renderSide(); }
        const old = ev.target.closest('[data-past]'); if (old) return pastTrack(old);
        const jump = ev.target.closest('[data-jump]'); if (jump) { const [lon, lat] = jump.dataset.jump.split(',').map(Number); return map.flyTo({ center: [lon, lat], zoom: Math.max(map.getZoom(), 7) }); }
        const row = ev.target.closest('[data-feed]'); if (row) { const [id, i] = row.dataset.feed.split(':'), l = layer(id), s = live[id]; if (s && s.rows[i]) go({ lon: s.rows[i][0], lat: s.rows[i][1], zoom: 6, l, q: Object.fromEntries(s.cols.map((n, k) => [n, s.rows[i][k]])) }); return; }
        const ch = ev.target.dataset.channel; if (ch) { renderTv.now = ch; renderTv(el('at-side')); }
    }
