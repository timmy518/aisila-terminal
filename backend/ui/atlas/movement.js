    function viewCells() { const b = map.getBounds(), w = (b.getEast() - b.getWest()) * 60 * Math.max(0.2, Math.cos(map.getCenter().lat * Math.PI / 180)), t = (b.getNorth() - b.getSouth()) * 60; return b.getWest() > b.getEast() ? Infinity : Math.max(1, Math.ceil(w / 470)) * Math.max(1, Math.ceil(t / 470)); }  // 서버의 live_flights와 같은 셈: 화면을 덮는 데 드는 원의 수
    const MOVERS = { flights: ['track', 'gs', 40, 100], mil: ['track', 'gs', 40, 100], ships: ['cog', 'sog', 0.5, 300] };  // [방향 칸, 속도 칸(노트), 이 속도 아래는 그대로 둠, 받은 뒤 몇 초까지 이어 그릴지]
    function animate() {  // 새 자료가 오기 전까지, 마지막 속도와 방향 그대로 조금씩 옮겨 그린다. 다음 자료가 오면 실제 위치로 맞춰진다
        animate.n = (animate.n || 0) + 1;
        conf.layers.forEach((l) => {
            const m = MOVERS[l.kind === 'flights' ? 'flights' : l.id], s = live[l.id], src = map.getSource('a-' + l.id);
            if (!m || !s || !s.rows || !s.rows.length || !s.cols || !state.on[l.id] || !src || s.rows.length > 8000 || (s.rows.length > 4000 && animate.n % 2)) return;  // 아주 많을 때(전 세계 선박)는 이어 그리지 않는다
            const dt = (Date.now() - s.at) / 1000 + (s.age || 0), ti = s.cols.indexOf(m[0]), vi = s.cols.indexOf(m[1]), gi = s.cols.indexOf('ground'), ai = s.cols.indexOf('age');
            if (dt > m[3] + 2 && s.frozen) return;  // 자료가 너무 오래됐으면 더 옮기지 않는다
            s.frozen = dt > m[3];
            if (!s.feats) s.feats = points(s.cols, s.rows).features;
            for (let i = 0; i < s.rows.length; i++) {
                const r = s.rows[i], v = r[vi];
                if (!(v > m[2]) || (gi >= 0 && r[gi])) continue;
                const t = Math.min(dt + (ai >= 0 ? r[ai] : 0), m[3]), d = v * t / 3600 / 60, a = r[ti] * Math.PI / 180, lat = r[1] + d * Math.cos(a);  // 그 위치가 찍힌 때부터 지난 시간만큼 (너무 오래된 위치는 더 옮기지 않는다)
                s.feats[i].geometry.coordinates = [r[0] + d * Math.sin(a) / Math.max(0.1, Math.cos(lat * Math.PI / 180)), lat];
            }
            src.setData({ type: 'FeatureCollection', features: s.feats });
            if (picked && picked.l === l) track();
        });
    }
