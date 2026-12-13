    // ---------------------------------------------------------------- 토스증권 Open API 열쇠 칸 (2026-10-27 사용자 "키는 니가 api넣는칸을 따로 만들어줘 그럼 넣을게")
    // 서버(toss.py → data/settings.json)에 저장한다. 넣은 값은 다시 보여 주지 않는다. 시세 줄에 붙이는 것은 사용자 승인 뒤
    const TOSS_KEYS = [['toss_client_id', 'client_id', 'tsck_live_…'], ['toss_client_secret', 'client_secret', 'WTS 화면의 복사 단추로 붙여 넣기']];
    let tossState = null, tossMsg = '';  // tossState: null 읽는 중 · false 서버에 아직 없음(다시 켜기 전) · 상태
    function tossSection() {
        const s = tossState, has = (k) => !!(s && s.keys && s.keys[k]);
        const rows = TOSS_KEYS.map(([k, label, ph]) => `<div class="set-row"><label>${label} <small>${s ? (has(k) ? '들어가 있음 — 값은 다시 보여 주지 않습니다. 바꾸려면 새로 넣으세요' : '비어 있음') : s === false ? '' : '서버 상태를 읽는 중…'}</small></label><input type="password" class="set-input" id="toss-${k}" autocomplete="new-password" spellcheck="false" placeholder="${esc(ph)}"></div>`).join('');
        const tok = !s ? (s === false ? '서버를 다시 시작해야 이 칸이 동작합니다 (toss.py)' : '') : s.token.have ? `토큰 있음 · ${Math.round(s.token.left_sec / 60)}분 남음 · 받은 횟수 ${s.token.issued}` : s.token.fail ? `토큰 없음 — ${s.token.fail}` : (has('toss_client_id') && has('toss_client_secret') ? '토큰은 아직 안 받음 — 연결 시험을 누르세요' : '열쇠 두 개를 넣으세요');
        const lim = s && s.groups ? Object.entries(s.groups).map(([g, v]) => `${g} ${v.seen || v.doc}${v.seen ? '' : '(문서 값)'} → 초당 ${v.use_per_sec}${v.calls ? ` · ${v.calls}회` : ''}${v.hits429 ? ` · 429 ${v.hits429}번` : ''}${v.paused_sec ? ` · ${v.paused_sec}초 멈춤` : ''}`) : [];
        const kr = s && s.streams && s.streams.kr, uw = s && s.streams && s.streams.us, us = s && s.us, ago = (sec) => (sec == null ? '' : sec < 60 ? `${sec}초 전` : `${Math.round(sec / 60)}분 전`);
        const wsLine = (w) => `${w.state} · 종목 ${w.codes}개 (구독 ${w.subscribed}${w.rejected ? ` · 거부 ${w.rejected}` : ''}) · 받은 체결 ${w.trades}${w.last_trade_sec != null ? ` (마지막 ${ago(w.last_trade_sec)})` : ''}${w.error ? ` · 마지막 오류 ${w.error}` : ''}`;
        const md = s && s.usage && s.usage.MARKET_DATA != null ? Math.round(s.usage.MARKET_DATA * 100) : null;
        const lines = !(kr && us) ? [] : [`국내 실시간 체결 (시장 탭 국내 체결 테이프 ${Object.keys(TAPE_STOCKS_KR).length}종목, 차트·리서치 탭의 국내 종목, 남는 자리에 지도 탭 한국 지도 — 웹소켓 100종목까지, 호출 한도 안 씀): ${wsLine(kr)}`,
            `미국 (데이마켓엔 늘 · 프리·정규·애프터엔 Yahoo가 끊겼을 때만): ${us.mode}${us.day_windows.length ? ` · 데이마켓 ${us.day_windows.join(', ')}` : ''}`,
            `　웹소켓 ${uw.codes}종목: ${wsLine(uw)}`,
            `　나머지 현재가 조회: ${us.rest_syms}종목 · ${us.rest_every}초마다${us.polls ? ` · 바뀐 값 ${us.rows}` : ''}${us.missing ? ` · 토스에 없는 종목 ${us.missing}` : ''}${us.error ? ` · 마지막 오류 ${us.error}` : ''}`,
            `현재가 묶음 사용률 (최근 10초): ${md == null ? '-' : md + '%'} — 50% 넘으면 조회 간격을 두 배로`];
        return `<div class="set-sec" id="set-toss"><h3>토스증권 Open API <small>국내·미국 시세 (미국 데이마켓 포함) · 서버에 저장</small></h3>${rows}
            <div class="set-row"><label>${esc(tok)}</label><button type="button" class="chip" data-a="toss-save">넣기</button><button type="button" class="chip" data-a="toss-test">연결 시험</button><button type="button" class="chip" data-a="toss-clear">지우기</button></div>
            ${tossMsg ? `<div class="set-note toss-out">${esc(tossMsg).replace(/\n/g, '<br>')}</div>` : ''}
            ${lines.length ? `<div class="set-note toss-out">${lines.map(esc).join('<br>')}</div>` : ''}
            <div class="set-note">빈 칸은 그대로 둡니다. <b>허용 IP</b>: 토스증권 WTS 설정 &gt; Open API &gt; 허용 IP 관리에 NAS 공인 IP${s && s.public_ip ? ` <b>${esc(s.public_ip)}</b>` : ''}(PC와 같은 IP)를 등록해야 합니다. 토큰은 클라이언트당 1개라 같은 열쇠로 다른 프로그램이 토큰을 받으면 이쪽이 끊깁니다.
            ${lim.length ? `<br>호출 한도 (API 묶음마다 초당 · 응답 머리에 실제 값이 오면 그것을 따르고, 그 80% 빠르기로 고르게 부름):<br>${lim.map(esc).join('<br>')}` : ''}</div></div>`;
    }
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
