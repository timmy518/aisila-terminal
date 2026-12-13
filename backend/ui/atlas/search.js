    function alarm(z, text, r) {
        state.alerts.unshift({ t: Math.floor(Date.now() / 1000), zone: z.name, text, lon: r[0], lat: r[1] }); state.alerts = state.alerts.slice(0, 120); save();
        say(`[${z.name}] ${text}`);
        try { if (window.Notification && Notification.permission === 'granted') new Notification(`관제 · ${z.name}`, { body: text }); } catch (e) { /* 알림을 못 쓰는 브라우저 */ }
        if (tab === 'feed') renderSide();
    }
    function go(h) { el('at-found').hidden = true; map.flyTo({ center: [h.lon, h.lat], zoom: Math.max(map.getZoom(), h.zoom || 9) }); if (h.l) pick({ l: h.l, q: h.q, at: [h.lon, h.lat] }); }
    async function search(text) {
        if (text.length < 2) return;
        const hits = [], low = text.toLowerCase(), box = el('at-found');
        conf.layers.forEach((l) => { const s = live[l.id]; if (!s || !s.rows || !s.cols || hits.length > 12) return; ['name', 'cs', 'iata', 'reg'].forEach((c) => { const k = s.cols.indexOf(c); if (k < 0) return;
            s.rows.forEach((r) => { if (hits.length <= 12 && r[k] && String(r[k]).toLowerCase().includes(low)) hits.push({ name: String(r[k]), note: l.name, lon: r[0], lat: r[1], l, q: Object.fromEntries(s.cols.map((n, i) => [n, r[i]])) }); }); }); });
        box.hidden = false; box.innerHTML = '<div class="dim">찾는 중...</div>';
        try { (await getJSON(API + 'live/search?q=' + encodeURIComponent(text))).rows.forEach((r) => hits.push({ name: r.name, note: r.note, lon: r.lon, lat: r.lat, zoom: /country|state/.test(r.kind) ? 5 : 10 })); } catch (e) { /* 지명 찾기가 안 되면 화면에 있는 것만 */ }
        search.hits = hits;
        box.innerHTML = hits.map((h, i) => `<div data-i="${i}"><b>${esc(h.name)}</b> <span class="dim">${esc(h.note || '')}</span></div>`).join('') || '<div class="dim">찾은 것이 없습니다</div>';
    }
