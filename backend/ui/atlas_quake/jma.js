
    // ---------------------------------------------------------------- 기상청 지진·쓰나미 (30초마다, 브라우저가 직접)
    async function jma() {
        try {
            const [list, tsu] = await Promise.all([fetch(`${JMA}quake/data/list.json?_=${Date.now()}`).then((r) => r.json()),
                fetch(API + 'tsunami', { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null)]);  // 쓰나미는 서버가 정리 (jp_tsunami.py)
            quakes = merge(list); if (tsu) tsunami = tsu; jmaAt = Date.now(); jmaErr = '';
            fetch(QAPI + 'kr_impact', { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).then((d) => { if (d && Array.isArray(d.rows)) { krImpact = d.rows; if (openEid) renderList(); } }).catch(() => {});  // 한국 기상청 국외 지진 정보 (서버 60초 보관)
        } catch (e) { jmaErr = '기상청 지진 정보를 받지 못했습니다 (잠시 뒤 다시)'; }
        if (!attached) return;
        jmaZoom(); tsuZoom(); renderList(); renderTsunami(); paintQuakes(); renderToast();
        if (pin && (pin.kind === 'pick' || pin.kind === 'jma')) { const eid = pin.group.slice(pin.kind.length + 1), q = quakes.find((x) => x.eid === eid); if (q && q.lat != null) showPin(specQuake(q, pin.kind)); }  // 기상청이 진원·규모를 고쳐 발표하면 표지도 따라 고친다
    }
    function where(cod) {  // '+32.4+130.6-10000/' → [위도, 경도, 깊이 km]
        const m = /^([+-][\d.]+)([+-][\d.]+)(?:([+-]\d+))?\//.exec(cod || ''); if (!m) return null;
        return [parseFloat(m[1]), parseFloat(m[2]), m[3] ? Math.abs(parseInt(m[3], 10)) / 1000 : null];
    }
    function merge(list) {  // 같은 지진(eid)의 여러 발표를 하나로: 진원은 진원이 있는 마지막 발표, 진도는 진도가 있는 마지막 발표
        const by = new Map();
        (Array.isArray(list) ? list : []).slice().sort((a, b) => String(a.rdt).localeCompare(String(b.rdt))).forEach((x) => {
            if (!x.eid || x.ift === '取消') return;
            const q = by.get(x.eid) || { eid: x.eid };
            const at = where(x.cod);
            if (at) Object.assign(q, { lat: at[0], lon: at[1], depth: at[2], anm: x.anm, en: x.en_anm || '', mag: x.mag });
            if (x.maxi) q.maxi = x.maxi;
            if (Array.isArray(x.int) && x.int.length) q.int = x.int;
            q.at = q.at || x.at; q.ttl = x.ttl; q.rdt = x.rdt;
            if (!q.anm && x.anm) q.anm = x.anm;
            by.set(x.eid, q);
        });
        return [...by.values()].sort((a, b) => String(b.at).localeCompare(String(a.at)));
    }
