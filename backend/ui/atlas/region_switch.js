    // 지금 탭에 맞게 지도를 차린다: 나라 탭이면 전세계 지도(벡터)를 숨기고 그 나라 지도를 깔고 그 나라 둘레에 묶는다. changed: 탭이 바뀌었는가, instant: 움직임 없이 바로
    function applyRegion(changed, instant) {
        const r = regionOf(state.region), own = !!ownBases(r[0]);
        worldLayers.forEach(({ id, vis }) => { if (id !== 'background' && map.getLayer(id)) map.setLayoutProperty(id, 'visibility', own ? 'none' : vis); });
        try { map.setProjection({ type: r[0] === 'world' && state.globe ? 'globe' : 'mercator' }); } catch (e) { /* 지구본을 못 쓰는 브라우저 */ }
        el('at-globe').classList.toggle('on', !!state.globe);
        map.setMaxBounds(null); map.setMinZoom(own ? r[5] : 0);
        el('at-bases').innerHTML = baseList().map((b) => `<button type="button" class="chip" data-base="${b.id}" title="${esc(b.note || b.credit || '')}">${esc(b.name)}</button>`).join('');
        setBase(own ? state.baseOf[r[0]] : state.base);
        if (r[2]) { map.setMaxBounds(r[4]); map.fitBounds(r[2], { padding: fitPad(), duration: instant ? 0 : 700 }); }
        else if (changed) map.jumpTo({ center: state.view.center, zoom: state.view.zoom });
        paintRegion();
    }
    function setRegion(id) {
        const next = regionOf(id), prev = state.region;
        if (!booted) return;
        map.stop();  // 움직이던 지도를 멈춘다 (멈출 때 나는 '다 움직임' 알림이 아직 앞 탭의 것으로 처리되게, 탭을 바꾸기 전에)
        const changed = next[0] !== prev, preset = presetOf(next[0]);
        if (changed) state.sel[prev] = Object.assign({}, state.on);
        if (changed || preset) {
            // 켤 레이어를 정해 둔 탭은 고를 때마다(켜진 탭을 다시 눌러도) 그것만 켠다. 정해 두지 않은 탭은 처음엔 전세계 탭에서 켜 둔 것을 물려받고 그 뒤로는 탭마다 따로 기억한다
            const want = preset ? presetOn(preset) : Object.assign({}, state.sel[next[0]] || (prev === 'world' ? state.on : state.sel.world || state.on));
            // 처음 들어가는 탭이 물려받은 켜기 상태에서, 그 탭 전용(tabs) 레이어는 물려준 탭에선 못 켜는 것이라 '꺼짐'으로 적혀 있다 → 기본 켬(on)을 따른다 (2026-10-27)
            const from = preset || state.sel[next[0]] ? null : (prev === 'world' || state.sel.world ? 'world' : prev);
            if (changed) { state.region = next[0]; delete state.sel[next[0]]; pick(null); }
            conf.layers.forEach((l) => {
                if (l.kind === 'switch') return;  // 켜기·끄기 칸은 탭과 상관없이 따로 기억한다 (swOn)
                if (!allowed(l)) want[l.id] = false; else if (l.on && (!(l.id in want) || (from && l.tabs && !l.tabs.includes(from)))) want[l.id] = true;
                if (!!want[l.id] !== !!state.on[l.id]) turn(l, !!want[l.id]);
            });
        }
        applyRegion(changed, false);
        renderLayers(); save();
        say(`${next[1]} 지도`);
    }
    const visible = () => booted && (typeof onPage !== 'function' || onPage('atlas')) && (!document.hidden || Atlas.force);
    function shown() { if (map) { map.resize(); tick(true); } }
