    // ---------------------------------------------------------------- 옵션 자료 열쇠 칸 (12-08 — 파생 탭·리서치 옵션 요약의 출처. 서버 market.py → 암호화 볼트, 넣은 값은 다시 보여 주지 않는다)
    const OPT_KEY_ROWS = [['marketdata_token', 'MarketData.app 토큰', 'marketdata.app 무료 가입 → 대시보드의 API 토큰'], ['alpaca_key_id', 'Alpaca Key ID', '모의계좌(Paper Trading) API 키 — PK…'],
        ['alpaca_secret', 'Alpaca Secret Key', '모의계좌 Secret Key'], ['tradytics_key', 'Tradytics API 키', 'tradytics.com/developer/keys 의 키']];
    let optState = null, optMsg = '', optArm = '';  // optState: null 읽는 중 · false 서버에 아직 없음(다시 켜기 전) · 상태 / optArm: 한 번 더 누르면 지울 열쇠
    function optKeysSection() {
        const s = optState, has = (k) => !!(s && s.keys && s.keys[k]);
        const rows = OPT_KEY_ROWS.map(([k, label, ph]) => `<div class="set-row"><label>${label} <small>${s ? (has(k) ? '들어가 있음 — 값은 다시 보여 주지 않습니다. 바꾸려면 새로 넣으세요' : '비어 있음') : s === false ? '' : '서버 상태를 읽는 중…'}</small></label>`
            + `<input type="password" class="set-input" id="opk-${k}" autocomplete="new-password" spellcheck="false" placeholder="${esc(ph)}">${has(k) ? `<button type="button" class="chip" data-a="opk-del:${k}">${optArm === k ? '한 번 더 누르면 지움' : '지우기'}</button>` : ''}</div>`).join('');
        const lines = [];
        if (s === false) lines.push('서버를 다시 시작해야 이 칸이 동작합니다 (market.py)');
        else if (s && s.sources) {
            const v = s.sources, md = v.marketdata || {}, al = v.alpaca || {}, tr = v.tradytics || {}, oc = v.occ || {};
            const tail = (x) => `${x.last ? ` · 마지막 ${x.last}${x.ok ? ` (${optNextText(x.ok)})` : ''}` : ''}${x.error ? ` · 오류 ${x.error}` : ''}${x.paused_sec ? ` · ${Math.ceil(x.paused_sec / 60)}분 쉼` : ''}`;
            lines.push(`차례: ${(s.order || []).map((k) => (v[k] || {}).name || k).join(' → ')} → OCC(미결제약정만) — 앞 출처가 체인을 주면 뒤는 부르지 않고, 빈 칸만 OCC 값·계산으로 채웁니다`);
            lines.push(`MarketData.app: ${has('marketdata_token') ? '열쇠 있음' : '열쇠 없음 (AAPL 견본만)'}${md.limit ? ` · 크레딧 ${md.remaining} / ${md.limit} 남음` : ''}${md.reset ? ` · 초기화 ${optNextText(md.reset)}` : ''}${md.last_cost ? ` · 지난 호출 ${md.last_cost}크레딧` : ''}${tail(md)}`);
            if (s.md_session) lines.push(`　무료 자료는 다 닫힌 장만: 지금 받을 수 있는 날 ${monthDay(s.md_session)} · 다음 날 자료 ${optNextText(s.md_next)}`);
            lines.push(`Alpaca: ${has('alpaca_key_id') && has('alpaca_secret') ? '열쇠 있음' : has('alpaca_key_id') || has('alpaca_secret') ? '열쇠 하나만 있음 (둘 다 필요)' : '열쇠 없음'}${al.calls ? ` · 부른 횟수 ${al.calls}` : ''}${tail(al)}`);
            lines.push(`Tradytics: ${has('tradytics_key') ? '열쇠 있음' : '열쇠 없음'}${tr.day_left != null ? ` · 오늘 남은 횟수 ${tr.day_left}` : ''}${tail(tr)}`);
            lines.push(`OCC: 열쇠 필요 없음${tail(oc)}`);
            if (s.cached && s.cached.length) lines.push(`기억 중: ${s.cached.slice(0, 12).map((c) => `${c.sym}(${c.source || ''}${c.session ? ' ' + monthDay(c.session) : ''})`).join(' · ')} — 다음 자료가 나올 때까지 다시 부르지 않습니다`);
        }
        return `<div class="set-sec" id="set-optkeys"><h3>옵션 자료 <small>파생 탭 · 리서치 옵션 요약 · 서버에 저장</small></h3>${rows}
            <div class="set-row"><label>빈 칸은 그대로 둡니다 · 넣으면 다시 켜지 않아도 바로 씁니다(서버가 기억해 둔 옵션 자료는 비움)</label><button type="button" class="chip" data-a="opk-save">넣기</button></div>
            ${optMsg ? `<div class="set-note toss-out">${esc(optMsg)}</div>` : ''}
            ${lines.length ? `<div class="set-note toss-out">${lines.map(esc).join('<br>')}</div>` : ''}
            <div class="set-note">가입은 직접 하셔야 합니다(계정·이메일). <b>MarketData.app</b> 무료: 하루 100크레딧(미 동부 9:30 초기화 = 한국 23:30, 서머타임 땐 22:30) · 다 닫힌 장의 자료만(그날 자료는 다음 거래일 개장 때 열림) · 계약 1,000개당 1크레딧(SPY 약 13 · AAPL 약 4).
            <b>Alpaca</b> 모의계좌: 하루 한도 없음(분당 200번) · 장중 15분 지연 · 호가는 참고값(indicative) · 지수 옵션 없음. <b>Tradytics</b> 무료: 하루 50번(한국 09:00 초기화) · 분당 5번이라 큰 종목은 몇 분 걸림. <b>OCC</b>: 열쇠 없이 미결제약정만.</div></div>`;
    }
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
