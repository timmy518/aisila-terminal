
    // ---------------------------------------------------------------- 레이어 그리기
    const ids = (l) => ['-cl', '-cn', '', '-lb'].map((s) => 'a-' + l.id + s);
    function colorOf(l) {
        if (l.kind === 'flights') return ['case', ['!=', ['coalesce', ['get', 'sanc'], ''], ''], '#ff00ff', ['==', ['get', 'mil'], 1], '#ff4444', ['==', ['get', 'ground'], 1], '#777777', ['interpolate', ['linear'], ['get', 'alt'], 0, '#ff8c42', 10000, '#e6d35c', 25000, '#22dd66', 40000, '#00bfff']];
        if (l.colorProp) return ['coalesce', ['get', l.colorProp], l.color || '#00bfff'];
        if (l.colorScale) { const e = ['interpolate', ['linear'], ['to-number', ['get', l.colorScale.prop], l.colorScale.stops[0][0]]]; l.colorScale.stops.forEach(([v, c]) => e.push(v, c)); return e; }
        if (!l.colorBy) return l.color || '#ffb000';
        const e = ['match', ['to-string', ['get', l.colorBy.prop]]]; Object.entries(l.colorBy.map).forEach(([k, v]) => e.push(k, v)); e.push(l.colorBy.other || '#aaaaaa'); return e;
    }
    function sizeOf(l, fallback) {
        const s = l.size;
        if (s == null) return fallback; if (typeof s === 'number') return s;
        if (s.map) { const e = ['match', ['to-string', ['get', s.prop]]]; Object.entries(s.map).forEach(([k, v]) => e.push(k, v)); e.push(fallback); return e; }
        return ['interpolate', ['linear'], ['to-number', ['get', s.prop], s.in[0]], s.in[0], s.out[0], s.in[1], s.out[1]];
    }
    // 색 네모 + 글자 표지 층 (예: 관측점 진도 '5약', 쓰나미 높이 '3m') — 그림은 badgeImage 가 그때그때 만든다 (2026-10-27).
    // l.badge = { text: 글자 칸, sort: 겹칠 때 먼저 자리 잡을 큰 값 칸, ring: 참이면 흰 테두리 칸, skip: 표지 없이 점만 둘 글자, overlap: 겹쳐도 다 그림 }
    function badges(l, lid, src, filter, color) {
        const b = l.badge, f = b.skip != null ? ['all', filter, ['!=', ['to-string', ['get', b.text]], String(b.skip)]] : filter;
        map.addLayer({ id: lid, type: 'symbol', source: src, filter: f, layout: {
            'icon-image': ['concat', 'bdg|', ['to-string', ['get', b.text]], '|', ['to-string', color], b.ring ? ['case', ['to-boolean', ['get', b.ring]], '|w', ''] : ''],
            'icon-size': ['interpolate', ['linear'], ['zoom'], 3, 0.75, 7, 1, 11, 1.2], 'icon-allow-overlap': !!b.overlap, 'icon-padding': 1,
            'symbol-sort-key': b.sort ? ['-', 0, ['to-number', ['get', b.sort], 0]] : 0 } });  // 겹치면 큰 값(센 곳)부터 자리를 잡고, 가려진 곳은 작은 점만
    }
