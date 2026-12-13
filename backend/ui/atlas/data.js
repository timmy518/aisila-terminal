
    // ---------------------------------------------------------------- 자료 받기
    function request(l) {
        if (l.kind === 'flights') { const b = map.getBounds(); return `live/flights?w=${b.getWest().toFixed(2)}&s=${b.getSouth().toFixed(2)}&e=${b.getEast().toFixed(2)}&n=${b.getNorth().toFixed(2)}`; }
        if (l.view === 'bbox') { const b = map.getBounds(); return `${l.src}?w=${b.getWest().toFixed(2)}&s=${b.getSouth().toFixed(2)}&e=${b.getEast().toFixed(2)}&n=${b.getNorth().toFixed(2)}&z=${map.getZoom().toFixed(1)}`; }
        if (l.view === 'point') { const c = map.getCenter(), far = map.getBounds().getNorthEast(), km = c.distanceTo(far) / 1000; return `${l.src}?lat=${c.lat.toFixed(2)}&lon=${c.lng.toFixed(2)}&r=${Math.round(Math.min(250, Math.max(10, km)))}`; }
        return l.src;
    }
    async function pull(l, moved) {
        const s = live[l.id] = live[l.id] || {};
        if (s.busy || !state.on[l.id]) return;
        if (l.minzoom && map.getZoom() < l.minzoom && l.view) { s.note = `${l.minzoom}단계 이상으로 가까이 보면 표시`; s.rows = []; if (map.getSource('a-' + l.id)) draw(l, EMPTY); return renderCount(l); }
        s.busy = true; if (!s.rows) { s.note = '받는 중'; renderCount(l); }
        try {
            const url = request(l), once = !l.every && !l.view && l.kind !== 'flights';
            const body = once ? await (sets[url] = sets[url] || getJSON(API + url)) : await getJSON(API + url);
            if (!state.on[l.id]) return;
            s.at = Date.now(); s.every = body.loading ? 15 : body.every || l.every; s.note = body.need ? '열쇠 필요' : body.loading ? '모으는 중' : '';  // 서버가 아직 모으는 중이면 15초 뒤에 다시 묻는다
            if (l.kind === 'countries') { s.values = body; paintCountries(l); s.count = Object.keys(body).length; }
            else if (l.kind === 'radar') { rasterOn(l, [body.tiles], 7); s.count = null; s.note = ago(body.ts); }
            else if (l.kind === 'h3') { await script(LIB.h3); s.rows = body.rows; s.count = body.rows.length; s.note = body.day; draw(l, cells(body.rows)); }
            else if (body.type === 'FeatureCollection') { s.count = body.features.length; s.geo = body; draw(l, body); }
            else {
                let rows = body.rows; if (l.only) { const k = body.cols.indexOf(l.only.prop); rows = rows.filter((r) => (l.only.min != null ? r[k] != null && r[k] >= l.only.min : r[k] === l.only.is)); }
                if (l.colorScale) { const k = body.cols.indexOf(l.colorScale.prop); if (k >= 0) rows = rows.filter((r) => r[k] != null); }
                s.cols = body.cols; s.rows = rows; s.count = body.shown && body.shown > rows.length ? body.shown : rows.length;
                s.feats = null; s.age = body.ts && (MOVERS[l.id] || l.kind === 'flights') ? Math.min(900, Math.max(0, Date.now() / 1000 - body.ts)) : 0;  // 받은 자료가 몇 초 전의 것인지 (움직임을 이어 그릴 때 쓴다)
                if (l.kind === 'flights') { s.world = !!body.world; s.limit = body.limit || 12; s.note = s.world ? `전 세계 한 장 · ${Math.round(body.every || 900) >= 600 ? '15분마다 (열쇠를 넣으면 30초)' : body.every + '초마다'} · 가까이 보면 더 자주` : `${body.source || ''} · ${body.every || 10}초마다`; }
                if (body.stream && !/받는 중/.test(body.stream) && !body.web) s.note = body.stream;
                draw(l, points(body.cols, rows));
                if (picked && picked.l === l) track();
                watch(l, s);
            }
            if (l.feed && tab === 'feed') renderSide();
        } catch (err) { const code = (String(err && err.message).match(/ (\d{3})$/) || [])[1]; s.note = `받지 못함${code ? ' (' + code + ')' : ''} · 30초 뒤 다시`; s.failed = Date.now(); if (!l.every && !l.view) delete sets[request(l)]; }
        finally { s.busy = false; renderCount(l); }
    }
