
    // Yahoo 스트림 대신 받기 (2026-10-27 사용자 "그렇게 시도해봐"): 이 브라우저가 Yahoo 스트림에 직접 못 붙으면 NAS(yahoo_relay.py)가 대신 붙어 받은 값을 1초마다 가져온다.
    // 사용자 크롬은 Yahoo 연결이 열리기 전에 실패했다(같은 PC의 다른 프로그램·브라우저는 됨 — 확장·쿠키로 봄). 직접 되는 브라우저는 NAS를 쓰지 않는다
    // 10-27 사용자 "야후직접연결은 지금까지 한번도 안됐으니 NAS통해서 바로그냥 되도록 해": 사용자 크롬은 Yahoo 직접 연결이 한 번도 열리지 않았다 → 직접 연결을 쓰지 않는다 (되살리려면 true)
    const YAHOO_DIRECT = false;
    let yRelay = !YAHOO_DIRECT, yFails = 0, ySeq = 0, yBusy = false, yRelayAt = 0, yRelaySrc = 'yahoo';  // yRelaySrc: NAS가 지금 어디서 받나 (yahoo · google = 예비 경로)
    async function relayLoop() {  // 쉬지 않고 이어 받는다: 새 값이 없으면 NAS가 2초까지 기다렸다 답하고, 많아야 초당 4번 (10-27 — 1초마다 가져오던 것을 바꿈)
        const nap = (ms) => new Promise((done) => setTimeout(done, ms));
        for (;;) {
        if (!yRelay || document.hidden) { await nap(1000); continue; }
        const t0 = Date.now();
        try {
            const syms = [...new Set([...streamBase, ...Object.keys(TAPE_STOCKS), ...tickSubs.keys()])].filter((s) => !s.endsWith('-USD'));  // 크립토는 바이낸스가 맡는다
            const data = await getJSON(`/api/mkt/yrelay?wait=2&after=${ySeq}&syms=${encodeURIComponent(syms.join(','))}${mapLive ? '&set=map' : ''}`);
            ySeq = data.seq; yRelayAt = Date.now(); yRelaySrc = data.src || 'yahoo';
            data.rows.forEach(([sym, price, hours, time]) => {
                const tick = { sym, price, time };
                if (hours != null) tick.hours = hours;
                yahooTick(tick);
                if (mapLive) onMapTick({ sym, price, time, hours: tick.hours });
            });
            const mark = $('mk-live'); if (mark && (data.open || yRelaySrc !== 'yahoo')) { mark.textContent = yRelaySrc === 'toss-day' ? '● 토스 데이마켓 (NAS 경유)' : yRelaySrc === 'toss-fb' ? '● 토스 예비 (NAS 경유 · Yahoo 끊김)' : '● 실시간 (NAS 경유)'; mark.className = 'sub live'; }
        } catch (err) { await nap(3000); }  // 잠깐 실패 (서버를 다시 켜기 전이면 404)
        await nap(Math.max(0, 250 - (Date.now() - t0)));
        }
    }
