
    // 국내 테이프의 기준값: 서버(/tape?mkt=kr — 네이버 한 번에 40종목)에서 전일 종가와 '오늘 장이 열렸나'를 받는다. 국내 테이프를 띄울 수 있는 때에만,
    // 장이 열린 날은 5분마다(기준값), 아직 모르거나 휴장이면 1분마다(09시 첫 체결을 기다림). 가격은 아직 값이 없는 종목에만 쓴다 (실시간 값은 /trades 로 온다)
    function checkKrTape() {
        if (document.hidden || !onPage('market') || !(tapeMode === 'kr' || (tapeMode === 'auto' && krWindow()))) return;
        if (Date.now() - krSeedAt < (krOpenToday() === true ? 300000 : 60000)) return;
        krSeedAt = Date.now();
        getJSON('/api/mkt/tape?mkt=kr').then((data) => {
            if (!data || !('open_today' in data)) { krSupported = false; return; }  // 서버가 아직 옛 코드 (다시 켜기 전) — 미국 테이프 값이 온다
            krSupported = true;
            if (data.open_today !== null) krOpen = { day: krToday(), open: data.open_today };
            (data.rows || []).forEach((r) => {
                if (!TAPE_STOCKS_KR[r.sym]) return;
                if (r.prev) tapePrev[r.sym] = r.prev;
                if (r.price && lastStock[r.sym] === undefined) lastStock[r.sym] = r.price;
            });
            updateTapeHead();
        }).catch((err) => console.warn(err));
    }
