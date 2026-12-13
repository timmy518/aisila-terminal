
    // ---------------------------------------------------------------- 위성: 궤도 요소를 받아 두고 위치는 여기서 계산한다
    async function loadSats(l) {
        const s = live[l.id] = live[l.id] || {}; s.busy = true; s.note = '받는 중'; renderCount(l);
        try {
            await script(LIB.sat);
            const lists = await Promise.all(l.sats.map((g) => (sets['sat:' + g] = sets['sat:' + g] || getJSON(API + 'live/sats?group=' + g))));
            s.recs = [];
            lists.forEach((body) => body.tle.forEach(([name, l1, l2]) => { try { s.recs.push({ name, rec: satellite.twoline2satrec(l1, l2), id: l1.slice(2, 7).trim(), incl: Number(l2.slice(8, 16)), period: 1440 / Number(l2.slice(52, 63)) }); } catch (e) { /* 깨진 줄 */ } }));
            s.note = ''; s.at = Date.now(); moveSats(l);
        } catch (err) { s.note = '받지 못함 · 1분 뒤 다시'; s.failed = Date.now(); l.sats.forEach((g) => delete sets['sat:' + g]); }
        finally { s.busy = false; renderCount(l); }
    }
    function satAt(r, date) {
        const pv = satellite.propagate(r.rec, date); if (!pv || !pv.position) return null;
        const geo = satellite.eciToGeodetic(pv.position, satellite.gstime(date));
        return [satellite.degreesLong(geo.longitude), satellite.degreesLat(geo.latitude), geo.height, pv.velocity ? Math.hypot(pv.velocity.x, pv.velocity.y, pv.velocity.z) : 0];
    }
    function moveSats(l) {
        const s = live[l.id]; if (!s || !s.recs || !state.on[l.id]) return;
        const date = new Date(); s.moved = Date.now(); s.cols = ['lon', 'lat', 'name', 'alt', 'speed', 'norad', 'incl', 'period']; s.rows = [];
        s.recs.forEach((r) => { const p = satAt(r, date); if (p && isFinite(p[0]) && isFinite(p[1])) s.rows.push([+p[0].toFixed(3), +p[1].toFixed(3), r.name, Math.round(p[2]), +p[3].toFixed(2), r.id, r.incl, Math.round(r.period)]); });
        s.count = s.rows.length;
        draw(Object.assign({}, l, { icon: 'sat', size: l.size || 0.7, label: 'name' }), points(s.cols, s.rows));
        if (picked && picked.l === l) track();
        renderCount(l);
    }
    function orbit(l, norad) {  // 앞으로 한 바퀴의 지상 궤적
        const r = (live[l.id].recs || []).find((x) => x.id === String(norad)); if (!r) return [];
        const lines = [[]], t0 = Date.now(), span = Math.min(r.period, 1440) * 60000;
        for (let k = 0; k <= 120; k++) { const p = satAt(r, new Date(t0 + span * k / 120)); if (!p) continue; const cur = lines[lines.length - 1]; if (cur.length && Math.abs(cur[cur.length - 1][0] - p[0]) > 180) lines.push([]); lines[lines.length - 1].push([p[0], p[1]]); }
        return lines.filter((x) => x.length > 1);
    }
