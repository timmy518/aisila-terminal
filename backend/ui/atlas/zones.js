
    // ---------------------------------------------------------------- 관심 구역: 그 안에 새로 들어온 것을 알린다 (이 탭을 열어 둔 동안)
    const WATCH = { mil: ['hex', '군용기'], sanctioned: ['id', '제재·감시 대상'], conflict: ['link', '충돌·시위'], quakes: ['link', '지진'], gdacs: ['link', '재난 경보'], eonet: ['link', '자연재해'], launches: ['name', '발사'] };
    const seen = {}, primed = {};
    const far = (a, b) => { const p = Math.PI / 180, h = Math.sin((b[1] - a[1]) * p / 2) ** 2 + Math.cos(a[1] * p) * Math.cos(b[1] * p) * Math.sin((b[0] - a[0]) * p / 2) ** 2; return 12742 * Math.asin(Math.sqrt(h)); };  // 두 점 사이 (km)
    function drawZones() {
        if (!booted) return;
        map.getSource('at-zones').setData({ type: 'FeatureCollection', features: state.zones.map((z) => { const ring = []; for (let i = 0; i <= 72; i++) { const a = Math.PI * i / 36, lat = z.lat + z.km / 111.2 * Math.cos(a); ring.push([z.lon + z.km / 111.2 * Math.sin(a) / Math.max(0.1, Math.cos(lat * Math.PI / 180)), lat]); }
            return { type: 'Feature', properties: { name: `${z.name} · ${z.km}km` }, geometry: { type: 'Polygon', coordinates: [ring] } }; }) });
    }
    function addZone(at, name, km) {
        state.zones.push({ id: Date.now().toString(36), name: name.slice(0, 24), lon: +at[0].toFixed(3), lat: +at[1].toFixed(3), km, all: false }); save(); drawZones();
        try { if (window.Notification && Notification.permission === 'default') Notification.requestPermission(); } catch (e) { /* 알림을 못 쓰는 브라우저 */ }
        say(`관심 구역 "${name}" ${km}km를 만들었습니다. 새로 들어오는 것을 "사건" 탭에 알립니다`); showTab('feed');
    }
    function watch(l, s) {
        if (!state.zones.length || !s.rows || !s.cols) return;
        const w = WATCH[l.id], craft = l.kind === 'flights' ? 'hex' : l.id === 'ships' ? 'mmsi' : null; if (!w && !craft) return;
        const kc = s.cols.indexOf(craft || w[0]), nc = s.cols.indexOf(l.kind === 'flights' || l.id === 'mil' ? 'cs' : 'name'), mc = s.cols.indexOf('mil'), sc = s.cols.indexOf('sanc');
        state.zones.forEach((z) => {
            const first = !primed[z.id + l.id]; primed[z.id + l.id] = true;  // 처음 받은 것은 이미 안에 있던 것이라 알리지 않는다
            s.rows.forEach((r) => {
                const special = (mc >= 0 && r[mc]) ? '군용기' : (sc >= 0 && r[sc]) ? '제재·감시 대상' : '';
                if (craft && !z.all && !special) return;
                if (Math.abs(r[1] - z.lat) > z.km / 100 || far([z.lon, z.lat], r) > z.km) return;
                const key = `${z.id}:${l.id}:${r[kc]}`; if (seen[key]) return; seen[key] = 1;
                if (!first) alarm(z, `${special || (w ? w[1] : l.name)} · ${r[nc] || r[kc]}`, r);
            });
        });
        if (Object.keys(seen).length > 60000) Object.keys(seen).forEach((k) => delete seen[k]);
    }
