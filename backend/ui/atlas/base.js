
    // ---------------------------------------------------------------- 바탕 지도
    function setBase(id) {
        const list = baseList(), base = list.find((b) => b.id === id) || list[0];
        if (ownBases(state.region)) state.baseOf[state.region] = base.id; else state.base = base.id;
        save();
        ['at-base2', 'at-base'].forEach((k) => { if (map.getLayer(k)) map.removeLayer(k); if (map.getSource(k)) map.removeSource(k); });
        const full = (tiles) => tiles.map((t) => (t.startsWith('/') ? location.origin + t : t));  // 우리 서버를 거치는 타일(/api/…)은 주소를 온전히
        const put = (k, tiles, paint) => { map.addSource(k, { type: 'raster', tiles: full(tiles), tileSize: 256, minzoom: base.minzoom || 0, maxzoom: base.maxzoom || 18, attribution: base.credit || '' }); map.addLayer({ id: k, type: 'raster', source: k, paint: paint || {} }, 'z-base'); };
        if (base.tiles) put('at-base', base.tiles, base.paint);
        if (base.over) put('at-base2', base.over);  // 위성 사진 위의 지명·도로 같은 겹침 그림
        const chips = el('at-bases'); if (chips) chips.querySelectorAll('.chip').forEach((b) => b.classList.toggle('on', b.dataset.base === base.id));
    }
    function dem() { if (!map.getSource('at-dem')) map.addSource('at-dem', { type: 'raster-dem', tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'], encoding: 'terrarium', tileSize: 256, maxzoom: 13, attribution: 'Mapzen Terrain Tiles' }); }
    function setGlobe(on) { if (state.region !== 'world') return; if (on && wxKind) setWeather(''); state.globe = on; save(); try { map.setProjection({ type: on ? 'globe' : 'mercator' }); } catch (e) { say('이 브라우저에서는 지구본을 쓸 수 없습니다'); } el('at-globe').classList.toggle('on', on); }
    function setRelief(on) { state.relief = on; save(); try { if (on) { dem(); map.setTerrain({ source: 'at-dem', exaggeration: 1.6 }); if (map.getPitch() < 20) map.easeTo({ pitch: 55 }); } else { map.setTerrain(null); map.easeTo({ pitch: 0 }); } } catch (e) { say('입체 지형을 켜지 못했습니다'); } el('at-relief').classList.toggle('on', on); }
