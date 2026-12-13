    // 틱이 오면 그 칸만 고친다 (50ms마다 모아서 — 체결이 많은 종목도 그 사이에 한 번). 섹터 머리 평균은 1초마다
    const mapTime = new Map(), mapPending = new Set();
    let mapRaf = 0, mapSecDirty = false;
    function queueTile(sym) { mapPending.add(sym); mapSecDirty = true; if (!mapRaf) mapRaf = setTimeout(flushTiles, 50); }  // 50ms마다 모아서 (화면 그리기 신호는 창이 가려지면 멈춰서 쓰지 않는다)
    function flushTiles() { mapRaf = 0; const syms = [...mapPending]; mapPending.clear(); syms.forEach(paintTile); }
    function paintTile(sym) {
        const r = mapBySym.get(sym); if (!r) return;
        Object.values(mapEls).forEach((els) => { const el = els.get(sym); if (el && el.isConnected) paintEl(el, r); });
    }
    function paintEl(el, r) {  // 칸 하나의 색과 등락률 글자 (한국 지도도 같이 씀 — 11-06)
        const pct = r[sectorTf], text = `${signed(pct)}%`;
        el.style.background = heatColor(pct, TF_CAP[sectorTf]);
        const span = el.querySelector('span');
        if (!span || span.textContent === text) return;
        const up = parseFloat(text) > parseFloat(span.textContent);
        span.textContent = text;
        // 번쩍임 대신 (10-27 사용자 "더 눈이 안아픈방식"): 등락률 글자색만 옅게 물들었다가 0.7초에 걸쳐 돌아온다
        span.style.transition = 'none'; span.style.color = up ? '#c8f2c8' : '#f2c8c8'; void span.offsetWidth;
        span.style.transition = 'color .7s ease-out'; span.style.color = '';
    }
    function paintHeadsIn(box, rows) {  // 섹터 머리의 평균 등락(비중 가중)만 고친다 — 미국·한국 지도 같이 (11-06)
        const avg = {};
        groupBy(rows, 'sector').forEach((g) => { avg[g.name] = g.items.reduce((sum, r) => sum + r.w * (r[sectorTf] || 0), 0) / g.v; });
        box.querySelectorAll('.sec-head[data-sec]').forEach((head) => {
            const v = avg[head.dataset.sec], span = head.querySelector('span');
            if (v == null || !span) return;
            const text = `${signed(v)}%`;
            if (span.textContent !== text) { span.textContent = text; span.className = v >= 0 ? 'up' : 'down'; }
        });
    }
    function paintSectorHeads() {
        ['pmap', 'map-big'].forEach((id) => {
            const box = $(id); if (!box || !box.offsetParent || (id === 'pmap' && mapMkt !== 'us')) return;  // 한국 지도엔 미국 섹터 평균을 쓰지 않는다
            paintHeadsIn(box, mapRows);
        });
    }
