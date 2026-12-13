    function tick(moved) {  // 1초마다: 다시 받을 때가 된 레이어를 받는다. 지도를 옮긴 뒤(moved)에는 화면 범위로 받는 레이어를 곧바로 다시 받는다
        const now = new Date();
        if (el('at-clock')) el('at-clock').textContent = `${now.toISOString().slice(11, 19)} UTC · ${now.toLocaleTimeString('ko-KR', { hourCycle: 'h23' })}`;
        if (!visible()) return;
        if (state.region === 'kr' && conf.keys.kma_key && Date.now() - (kmaUse.at || 0) > 60000) kmaUse();
        if (state.region === 'kr' && conf.keys.its_kr_key && Date.now() - (itsUse.at || 0) > 60000) itsUse();
        animate();
        conf.layers.forEach((l) => { try { step(l, moved); } catch (err) { console.warn('[관제]', l.id, err); } });
    }
    function step(l, moved) {
            if (!state.on[l.id]) return;
            const s = live[l.id] || {}, every = (s.every || l.every || 0) * 1000, views = l.view || l.kind === 'flights';
            if (l.kind === 'sats') { if (Date.now() - (s.moved || 0) >= (s.recs && s.recs.length > 2000 ? 3000 : 950)) moveSats(l); if (!s.recs && !s.busy && Date.now() - (s.failed || 0) > 60000) loadSats(l); return; }
            if (l.kind === 'daynight') { if (Date.now() - (s.at || 0) > 120000) { live[l.id] = { at: Date.now() }; draw(l, night()); } return; }
            if (l.kind === 'raster' || l.kind === 'hillshade' || l.kind === 'switch') return;  // switch: 받을 자료가 없는 켜기·끄기 칸 (지진 자동 확대 등)
            if (!s.at && !s.busy) { if (Date.now() - (s.failed || 0) > 30000) pull(l); return; }
            const still = l.kind === 'flights' && s.world && viewCells() > (s.limit || 12);  // 전 세계 한 장은 옮겨도 그대로다
            if ((moved && views && !still && Date.now() - s.at > 1500) || (every && Date.now() - s.at >= every)) pull(l, moved);
    }
