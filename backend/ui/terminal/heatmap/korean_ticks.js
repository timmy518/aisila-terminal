    const RE_KR_SYM = /^[0-9A-Z]{6}\.(KS|KQ)$/;  // 국내 종목코드 — 영문이 섞인 6자리(0126Z0 같은 새 코드)도
    const krTickAt = new Map(), krPending = new Set();  // 코드 -> { price, t: 체결 시각 ms, at: 받은 때 } 실시간으로 받은 마지막 값 · 다시 칠할 칸
    let krFlushT = 0, krHeadsDirty = false, krSeq = 0, krLeave = '';  // krLeave: 방금 떠난 한국 지도 — 서버가 30초 기다리지 않고 바로 빼게 다음 줄 요청에 실어 보낸다
    const krDay = (ms) => new Date(ms + 9 * 3600e3).toISOString().slice(0, 10);  // 체결 시각(ms) → 서울 날짜
    function krMapLive() { return onPage('map') && mapMkt !== 'us' && !!(krInfo && krInfo.live && krInfo.toss); }  // 한국 지도를 보는 중 · 국내 장 시간(서버 판단 — 평일 08~20시) · 서버가 실시간 판(재시작 뒤 — 옛 서버엔 줄이 없다)
    async function krLoop() {  // 지도 전용 실시간 줄을 이어 받는다 (요청은 새 값이 생길 때까지 서버가 붙잡고 있다가 돌려준다)
        const nap = (ms) => new Promise((done) => setTimeout(done, ms));
        for (;;) {
            if (document.hidden || !krMapLive()) { krSeq = 0; await nap(1000); continue; }  // 숨겨 두었다 돌아오면 밀린 값을 다시 틀지 않고 지금부터 받는다
            const want = mapMkt, leave = krLeave;
            try {
                const data = await getJSON(`/api/mkt/kmap/ticks?idx=${want}&after=${krSeq}${leave ? '&leave=' + leave : ''}`);
                krSeq = data.seq || 0;
                if (krLeave === leave) krLeave = '';
                if (want === mapMkt) (data.rows || []).forEach(([sym, price, time]) => { try { onKrRow(sym, price, time); } catch (err) { console.warn(err); } });
            } catch (err) { await nap(/ 404$/.test(err.message) ? 60000 : 5000); }  // 404: 서버가 아직 옛 코드 (다시 켜기 전)
        }
    }
    function onKrRow(sym, price, time) {
        if (!(price > 0) || !RE_KR_SYM.test(sym)) return;
        const code = sym.slice(0, 6), k = krTickAt.get(code);
        if (k && time && k.t && time < k.t) return;  // 늦게 도착한 옛 값은 버린다 (체결 시각 기준 — 실시간 체결과 현재가 조회가 섞여 온다)
        const r = krBySym.get(code);
        if (r && r.t && time && time < r.t) return;  // 지도에 이미 그린 서버 값(r.t = 그 가격의 체결 시각)보다 옛 체결도 버린다
        krTickAt.set(code, { price, t: time || 0, at: Date.now() });
        if (!r || r.price === price) return;
        mapApply(r, price, false);  // 서버가 준 오늘 기준 종가(b1·b5·b20 — 옛 서버면 서버 값에서 거꾸로 셈) 대비로 1D·5D·20D 를 다시
        queueKr(code);
    }
    function queueKr(code) { krPending.add(code); krHeadsDirty = true; if (!krFlushT) krFlushT = setTimeout(flushKr, 50); }  // 50ms마다 모아서 칠한다
    function flushKr() {
        krFlushT = 0;
        const codes = [...krPending], els = mapEls.pmap;
        krPending.clear();
        if (!els || mapMkt === 'us') return;
        codes.forEach((c) => { const el = els.get(c), r = krBySym.get(c); if (el && r && el.isConnected) paintEl(el, r); });
    }
    function syncKrLive() {  // 1초마다 (한국 지도를 보는 동안): 섹터 머리 평균 · 상태 줄
        if (mapMkt === 'us' || !onPage('map') || document.hidden) return;
        if (krHeadsDirty && krRows.length) { krHeadsDirty = false; paintHeadsIn($('pmap'), krRows); }
        paintKrStatus();
    }
