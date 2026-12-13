    function pick(next) {  // 고른 대상: 흰 고리로 표시하고 오른쪽에 상세를 띄운다
        picked = next; if (hls) { hls.destroy(); hls = null; }
        if (next) { next.trail = [next.at.slice()]; showTab('detail'); }
        ring(); renderSide();
    }
    function ring(extra) { const feats = picked ? [{ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: picked.at } }] : []; (extra || (picked && picked.lines) || []).forEach((c) => feats.push({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: c } })); map.getSource('at-pick').setData({ type: 'FeatureCollection', features: feats }); }
    function track() {  // 움직이는 대상(항공기·배·위성)은 위치가 바뀔 때마다 고리를 옮기고 지나온 길을 잇는다
        const s = live[picked.l.id], key = picked.l.kind === 'sats' ? 'norad' : picked.l.kind === 'flights' || picked.l.id === 'mil' ? 'hex' : picked.l.id === 'ships' ? 'mmsi' : null;
        if (!key || !s || !s.rows) return;
        const k = s.cols.indexOf(key), i = s.rows.findIndex((r) => String(r[k]) === String(picked.q[key])); if (i < 0) return;
        const row = s.rows[i], at = s.feats && s.feats[i] ? s.feats[i].geometry.coordinates : [row[0], row[1]];
        picked.at = [at[0], at[1]]; s.cols.forEach((c, n) => { if (n > 1) picked.q[c] = row[n]; });
        const last = picked.trail[picked.trail.length - 1]; if (Math.abs(last[0] - at[0]) + Math.abs(last[1] - at[1]) > 0.002) { picked.trail.push([at[0], at[1]]); if (picked.trail.length > 600) picked.trail.shift(); }
        ring((picked.lines || []).concat(picked.l.kind === 'sats' ? [] : [picked.trail]));
        if (picked.follow) map.easeTo({ center: picked.at, duration: 900, easing: (x) => x });
        const box = el('at-facts'); if (box && tab === 'detail' && Date.now() - (track.shown || 0) > 2500) { track.shown = Date.now(); box.innerHTML = facts(picked.l, picked.q); }
    }
