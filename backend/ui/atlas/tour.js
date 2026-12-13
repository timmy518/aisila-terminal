    // ---------------------------------------------------------------- 사고 자동 순회 (고를 수 있다: 위쪽 도구 줄의 '사고 자동 순회' 단추, 고른 것은 기억한다)
    // 켜 두면 '교통사고 (한국 도로)' 레이어의 사고를 새것부터 차례로 30초씩 보여 준다: 그 지점으로 날아가 고르고, 고르면 가까운 CCTV가 저절로 틀어진다(incident).
    // 새 사고가 들어오면 차례를 기다리지 않고 바로 그 사고로 간다. 관제 탭을 보고 있을 때만 돈다
    const tour = { at: 0, hold: 0, seen: null, last: '' };
    function setTour(on) {
        state.tour = on; save();
        el('at-tour').classList.toggle('on', on);
        tour.at = 0; tour.hold = 0; tour.seen = null;
        if (!on) return say('사고 자동 순회를 껐습니다');
        const l = layer('incidents_kr');
        if (l && !state.on[l.id]) { turn(l, true); renderLayers(); }  // 순회할 레이어가 꺼져 있으면 켠다
        say('사고 자동 순회를 켰습니다 · 30초마다 다음 사고로');
    }
    function tourTick() {
        if (!state.tour || state.region === 'jp' || !map || !conf || !visible() || Date.now() < tour.hold) return;
        const l = layer('incidents_kr'), s = live.incidents_kr, now = Date.now();
        if (!l || !s || !s.rows || !s.cols) return;
        if (!s.rows.length) { if (now - tour.at > 30000) { tour.at = now; say('지금 처리 중인 교통사고가 없습니다'); } return; }
        const t = s.cols.indexOf('ts'), keys = s.rows.map((r) => `${r[0]},${r[1]},${r[t]}`);  // 사고 하나를 가리키는 표시: 자리와 발생 시각
        let i = tour.seen ? keys.findIndex((k) => !tour.seen.has(k)) : -1;  // 지난번에 없던 사고가 있으면 그것부터
        const fresh = i >= 0;
        tour.seen = new Set(keys);
        if (!fresh) { if (now - tour.at < 30000) return; i = (keys.indexOf(tour.last) + 1) % keys.length; }
        tour.at = now; tour.last = keys[i];
        const r = s.rows[i];
        go({ lon: r[0], lat: r[1], zoom: 12, l, q: Object.fromEntries(s.cols.map((n, k) => [n, r[k]])) });
        say(fresh ? '새 사고가 들어왔습니다' : `사고 ${i + 1} / ${keys.length}`);
    }
