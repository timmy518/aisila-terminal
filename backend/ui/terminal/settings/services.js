    function optInputs() {
        const keep = {}; OPT_KEY_ROWS.forEach(([k]) => { const el = $('opk-' + k); if (el && el.value) keep[k] = el.value; });
        const act = document.activeElement; if (act && act.id && act.id.startsWith('opk-')) keep._focus = act.id;
        return keep;
    }
    function optRestore(keep) {
        OPT_KEY_ROWS.forEach(([k]) => { const el = $('opk-' + k); if (el && keep[k]) el.value = keep[k]; });
        if (keep._focus && $(keep._focus)) $(keep._focus).focus();
    }
    function optPaint() {
        const box = $('set-optkeys'); if (!box) return;
        const keep = optInputs(); box.outerHTML = optKeysSection(); optRestore(keep);
    }
    async function optKeysLoad() {
        try { optState = await getJSON('/api/mkt/options/status'); } catch (err) { optState = /404/.test(err.message) ? false : optState; }
        optPaint();
    }
    async function optPost(name, value) {
        const res = await fetch('/api/mkt/options/keys', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, value }) });
        if (res.status === 401) { location.href = '/login'; throw new Error('로그인이 풀렸습니다'); }
        if (res.status === 404 || res.status === 405) throw new Error('서버를 다시 시작해야 합니다 (market.py)');
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `${res.status}`);
        return data;
    }
    const optLabel = (k) => (OPT_KEY_ROWS.find((r) => r[0] === k) || [k, k])[1];
    async function optSave() {
        const vals = {}; OPT_KEY_ROWS.forEach(([k]) => { const el = $('opk-' + k); if (el && el.value.trim()) vals[k] = el.value.trim(); });
        const names = Object.keys(vals);
        if (!names.length) { optMsg = '넣을 값이 없습니다 (빈 칸은 그대로 둡니다)'; optPaint(); return; }
        try {
            for (const k of names) await optPost(k, vals[k]);
            names.forEach((k) => { const el = $('opk-' + k); if (el) el.value = ''; });
            Object.keys(optCache).forEach((k) => delete optCache[k]);  // 화면이 1분 기억한 체인도 비워 새 출처로 다시 받게
            optMsg = `넣었습니다: ${names.map(optLabel).join(' · ')} — 파생 탭을 다시 열면 새 출처로 받습니다`;
        } catch (err) { optMsg = `넣지 못했습니다: ${err.message}`; }
        optKeysLoad();
    }
    async function optDel(k) {
        if (optArm !== k) { optArm = k; optPaint(); setTimeout(() => { if (optArm === k) { optArm = ''; optPaint(); } }, 4000); return; }  // 확인 창 대신 4초 안에 두 번 눌러 지운다
        optArm = '';
        try { await optPost(k, ''); Object.keys(optCache).forEach((x) => delete optCache[x]); optMsg = `지웠습니다: ${optLabel(k)}`; } catch (err) { optMsg = `지우지 못했습니다: ${err.message}`; }
        optKeysLoad();
    }
