    // 알림 띠에 둘 한국 기상청 발표: 경보·주의보는 발효 중인 동안 · 정보는 발표 뒤 KMA_INFO_S · 해제는 KMA_OFF_S (서버는 발표 뒤 24시간까지 '지금 발표'로 준다)
    function kmaShow() {
        const k = kmaTsu; if (!k || !k.current || typeof k.level !== 'number' || k.level < 0) return null;
        const age = Date.now() / 1000 - (k.issued || 0);
        return k.level >= 2 || age <= (k.level === 1 ? KMA_INFO_S : KMA_OFF_S) ? k : null;
    }
    // 한국 기상청 발표 한 덩이: 이름·발표 시각 · 경보/주의보/해제 구역(기상청 글 그대로) · 지진 · 통보문 앞부분
    function kmaHtml(k) {
        const r = k.rec || {}, m = k.msg || {};
        const zone = (t, label, lvl) => (t ? `<br>${tsuTag({ color: KMA_COLOR[lvl], lvl, height: label })} ${h(t)}` : '');
        const eq = [r.loc, r.mag != null ? 'M' + r.mag : '', r.loc ? (r.local ? '국내 지진' : '국외 지진') : ''].filter(Boolean).join(' · ');
        const ann = m.ann ? (m.ann.length > 140 ? m.ann.slice(0, 140) + '…' : m.ann) : '';
        return `<b>한국 기상청 ${h(k.label || k.kind)}</b> · ${h(k.when)} 발표` + zone(r.warn, '경보', 3) + zone(r.adv, '주의보', 2) + zone(r.warn_off, '경보 해제', 0) + zone(r.adv_off, '주의보 해제', 0)
            + (eq ? `<br><small>${h(eq)}</small>` : '') + (ann ? `<br><small>${h(ann)}</small>` : '') + `<br><small>공식 발표 · 지도의 '지진해일 특보·정보' 레이어에 구역 자리(대략)</small>`;
    }
    function krZoom() {
        let moved = false;
        if (kmaTsu) {  // 한국 기상청 경보·주의보가 새로 나오면(처음 받은 상태는 바탕) 그 해안 구역으로 — 일본 쪽보다 먼저
            const k = kmaTsu.current && kmaTsu.level >= 2 ? kmaTsu : null, kkey = k ? String(k.key || '') : '';
            const fresh = kmaSeen !== null && kkey !== '' && kkey !== kmaSeen; kmaSeen = kkey;
            if (fresh && autoOn() && mapShown()) {
                const b = k.bbox || [128.3, 34.4, 131.0, 38.7];  // 구역 자리를 못 찾았으면 한국 동해안·남동 해안
                lastZoom = Date.now(); lastZoomKind = 'tsunami'; moved = true;
                try { map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 60, maxZoom: 8, duration: 1500, essential: true }); } catch (e) { /* 지도가 바뀌는 중 */ }
            }
        }
        const j = tsunami && tsunami.jma; if (!j) return;
        const keys = new Set((j.east_key || '').split('|').filter(Boolean));
        if (krSeen === null) { krSeen = keys; return; }  // 처음 받은 상태는 바탕
        const fresh = [...keys].filter((k) => !krSeen.has(k)); krSeen = keys;
        if (moved || !fresh.length || !j.east_bbox || !autoOn() || !mapShown()) return;  // 한국 기상청 특보로 방금 옮겼으면 일본 쪽으로는 옮기지 않는다
        const b = j.east_bbox, K = [128.3, 34.4, 131.0, 38.7];  // 한국 동해안·남동 해안까지 같이 보이게
        lastZoom = Date.now(); lastZoomKind = 'tsunami';
        try { map.fitBounds([[Math.min(b[0], K[0]), Math.min(b[1], K[1])], [Math.max(b[2], K[2]), Math.max(b[3], K[3])]], { padding: 60, maxZoom: 7, duration: 1500, essential: true }); } catch (e) { /* 지도가 바뀌는 중 */ }
    }
