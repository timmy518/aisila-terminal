    function tossInputs() {
        const keep = {}; TOSS_KEYS.forEach(([k]) => { const el = $('toss-' + k); if (el && el.value) keep[k] = el.value; });
        const act = document.activeElement; if (act && act.id && act.id.startsWith('toss-')) keep._focus = act.id;
        return keep;
    }
    function tossRestore(keep) {
        TOSS_KEYS.forEach(([k]) => { const el = $('toss-' + k); if (el && keep[k]) el.value = keep[k]; });
        if (keep._focus && $(keep._focus)) $(keep._focus).focus();
    }
    function tossPaint() {
        const box = $('set-toss'); if (!box) return;
        const keep = tossInputs(); box.outerHTML = tossSection(); tossRestore(keep);
    }
    async function tossLoad() {
        try { tossState = await getJSON('/api/mkt/toss/status'); } catch (err) { tossState = /404/.test(err.message) ? false : tossState; }
        tossPaint();
    }
    async function tossPost(path, body) {
        const res = await fetch('/api/mkt/toss/' + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
        if (res.status === 401) { location.href = '/login'; throw new Error('로그인이 풀렸습니다'); }
        if (res.status === 404) throw new Error('서버를 다시 시작해야 합니다 (toss.py)');
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `${res.status}`);
        return data;
    }
    async function tossSave(clear) {
        const vals = {}; TOSS_KEYS.forEach(([k]) => { const el = $('toss-' + k); vals[k] = clear ? '' : (el ? el.value.trim() : ''); });
        const names = Object.keys(vals).filter((k) => clear || vals[k]);
        if (!names.length) { tossMsg = '넣을 값이 없습니다 (빈 칸은 그대로 둡니다)'; tossPaint(); return; }
        try {
            for (const k of names) await tossPost('keys', { name: k, value: vals[k] });
            names.forEach((k) => { const el = $('toss-' + k); if (el) el.value = ''; });
            tossMsg = clear ? '열쇠 두 개를 서버에서 지웠습니다' : `넣었습니다: ${names.map((k) => k.replace('toss_', '')).join(' · ')} — '연결 시험'으로 확인하세요`;
        } catch (err) { tossMsg = `넣지 못했습니다: ${err.message}`; }
        tossLoad();
    }
    async function tossTest() {
        tossMsg = '시험 중… (토큰 받기 → 현재가 005930·AAPL → 미국 장 운영 시간)'; tossPaint();
        try {
            const r = await tossPost('test');
            const hm = (t) => (t ? String(t).slice(11, 16) : '');
            const ses = (v) => (v ? `${hm(v.startTime)}~${hm(v.endTime)}` : '없음');
            if (r.ok) {
                const u = r.us_today || {};
                tossMsg = `연결됨 ✓\n현재가: ${(r.prices || []).map((p) => `${p.symbol} ${p.price} ${p.currency}${p.at ? ` (${hm(p.at)})` : ''}`).join(' · ')}`
                    + `\n미국 ${u.date || ''} (한국 시각): 데이마켓 ${ses(u.dayMarket)} · 프리 ${ses(u.preMarket)} · 정규 ${ses(u.regularMarket)} · 애프터 ${ses(u.afterMarket)}`;
            } else tossMsg = `안 됨 — ${r.step === 'token' ? '토큰 받기' : r.step === 'keys' ? '열쇠' : '조회'} 단계: ${r.message || r.code}${r.hint ? `\n할 일: ${r.hint}` : ''}`;
        } catch (err) { tossMsg = `시험하지 못했습니다: ${err.message}`; }
        tossLoad();
    }
