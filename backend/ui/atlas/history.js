    async function pastTrack(row) {  // 지난 비행 하나의 길을 받아 그린다
        if (!picked || !picked.q.hex) return;
        const q = picked.q; say('지난 비행의 길을 받는 중...');
        try {
            const d = await getJSON(`${API}live/track?hex=${encodeURIComponent(q.hex)}&time=${row.dataset.past}`);
            if (!picked || picked.q !== q) return;
            if (!d.track || d.track.length < 2) return say('그 비행의 길은 기록에 없습니다');
            picked.lines = [d.track]; ring(picked.lines.concat([picked.trail]));
            const lons = d.track.map((c) => c[0]), lats = d.track.map((c) => c[1]);
            map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]], { padding: 60, maxZoom: 8 });
            row.parentNode.querySelectorAll('[data-past]').forEach((n) => n.classList.toggle('on', n === row)); say('');
        } catch (e) { say('그 비행의 길을 받지 못했습니다'); }
    }
    async function ship(box, q) {
        try {
            const d = await getJSON(API + 'live/ship?mmsi=' + encodeURIComponent(q.mmsi));
            if (!picked || picked.q !== q) return;
            const kv = (name, v) => (v ? `<div class="at-kv"><span>${name}</span><b>${esc(String(v))}</b></div>` : '');
            box.innerHTML = (d.listed ? `<div class="at-kv"><span>감시 목록</span><b class="lv4">${esc(d.listed.risk)}</b></div><div class="at-acts"><a class="chip" href="${esc(d.listed.link)}" target="_blank" rel="noopener">목록에서 보기 ↗</a></div>` : '')
                + kv('IMO 번호', d.imo) + kv('호출부호', d.call) + kv('크기', d.length ? `${d.length} × ${d.beam} m` : '') + kv('흘수', d.draught ? d.draught + ' m' : '')
                + (d.trail && d.trail.length > 1 ? `<div class="dim">점선은 받아 둔 지난 ${Math.round(d.trail.length * 2)}분 안팎의 길입니다.</div>` : d.name === undefined ? '<div class="dim">현재 수신한 선박 상세 정보가 없습니다.</div>' : '')
                + `<div class="at-acts"><a class="chip" href="https://www.vesselfinder.com/?mmsi=${encodeURIComponent(q.mmsi)}" target="_blank" rel="noopener">VesselFinder에서 보기 ↗</a></div>`;
            if (d.trail && d.trail.length > 1) { picked.lines = [d.trail]; ring(picked.lines.concat([picked.trail])); }
        } catch (e) { box.innerHTML = ''; }
    }
