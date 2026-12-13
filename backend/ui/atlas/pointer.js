
    // ---------------------------------------------------------------- 지도에서 가리키기·누르기
    const hit = (point) => { const layers = conf.layers.filter((l) => state.on[l.id]).flatMap((l) => ids(l)).filter((id) => map.getLayer(id)); return layers.length ? map.queryRenderedFeatures([[point.x - 4, point.y - 4], [point.x + 4, point.y + 4]], { layers }) : []; };
    const owner = (f) => layer(f.layer.id.replace(/^a-/, '').replace(/-(cl|cn|lb|ln)$/, ''));
    function hover(ev) {
        const p = ev.lngLat; el('at-pos').textContent = `${Math.abs(p.lat).toFixed(3)}°${p.lat >= 0 ? 'N' : 'S'} ${Math.abs(p.lng).toFixed(3)}°${p.lng >= 0 ? 'E' : 'W'}`;
        if (Date.now() - tipAt < 60) return; tipAt = Date.now();
        const f = hit(ev.point)[0], tip = el('map-tip');
        map.getCanvas().style.cursor = f ? 'pointer' : '';
        if (!f) { tip.hidden = true; return; }
        const l = owner(f), q = f.properties;
        tip.innerHTML = q.point_count ? `<b>${esc(l.name)}</b> ${q.point_count}건<br><span class="dim">눌러서 ${l.action === 'news' ? '목록 보기' : '펼치기'}</span>`
            : `<b>${esc(String(q[l.title || 'name'] || q.cs || q.name || l.name))}</b>${l.show && q[l.show[0]] != null ? ` <b style="color:var(--text-accent)">${esc(String(q[l.show[0]]))}${esc(l.show[1] || '')}</b>` : ''}<br><span class="dim">${esc(l.name)}${q.kind ? ' · ' + esc(String(q.kind)) : ''}${q.ts ? ' · ' + ago(q.ts) : ''}</span>`;
        placeTip(tip, ev.originalEvent);
    }
    function click(ev) {
        const f = hit(ev.point)[0];
        if (!f) return;
        const l = owner(f), q = f.properties;
        if (q.point_count) {
            if (l.action === 'news') return map.getSource('a-' + l.id).getClusterLeaves(q.cluster_id, 60, 0).then((leaves) => { showTab('detail'); listNews(l, leaves.map((x) => x.properties), f.geometry.coordinates); });
            return map.getSource('a-' + l.id).getClusterExpansionZoom(q.cluster_id).then((z) => map.easeTo({ center: f.geometry.coordinates, zoom: z + 0.5 }));
        }
        pick({ l, q, at: f.geometry.type === 'Point' ? f.geometry.coordinates.slice() : [ev.lngLat.lng, ev.lngLat.lat] });
    }
