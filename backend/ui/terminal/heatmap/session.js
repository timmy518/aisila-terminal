    // 체결 시각이 미국 정규장(뉴욕 평일 9:30~16:00)인가 — Finnhub 체결에는 장 구분이 없어서
    const NY_TIME = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
    function usRegular(ms) {
        const p = Object.fromEntries(NY_TIME.formatToParts(new Date(ms > 1e12 ? ms : Date.now())).map((x) => [x.type, x.value]));
        const m = Number(p.hour) * 60 + Number(p.minute);
        return p.weekday !== 'Sat' && p.weekday !== 'Sun' && m >= 570 && m < 960;
    }
    function paintMapExt() { ['pmap-ext', 'mapbig-ext'].forEach((id) => { if ($(id)) chips(id, [['reg', '정규장'], ['ext', '시간외 포함']], mapExt ? 'ext' : 'reg', setMapExt); }); }
    function setMapExt(v) {  // 고르면 서버 자료로 다시 그린 뒤 고른 방식대로 받은 틱을 다시 얹는다
        mapExt = v === 'ext'; store.set('mapExt', mapExt ? 'ext' : 'reg'); paintMapExt();
        loadMap().catch((err) => console.warn(err));
    }
    function syncMapLive() {  // 1초마다: 보일 때만 묶고, 바뀐 것이 있으면 다시 그린다
        const want = mapWanted();
        if (mapLive && !yRelay && mapSocks.length && !mapStat.opens && mapStat.errors >= mapSocks.length) yRelay = true;  // 지도용 직접 연결이 하나도 안 열리면 대신 받기로
        if (want !== mapLive) { mapLive = want; if (want && !yRelay) openMapSocks(); else closeMapSocks(); }  // 지도가 안 보이면(다른 페이지·창을 내림) 연결을 닫는다
        else if (mapLive && yRelay && mapSocks.length) closeMapSocks();  // 대신 받기로 넘어갔으면 직접 연결은 닫는다
        else if (mapLive && !yRelay && !mapSocks.length) openMapSocks();  // 직접 연결이 다시 되면 지도도 직접
        if (mapSecDirty && mapLive) { mapSecDirty = false; paintSectorHeads(); }  // 칸은 틱마다 바로, 섹터 머리 평균은 1초마다
        const recent = (m) => [...m].filter(([, t]) => Date.now() - t.at < 60000).map(([s]) => s);
        const fresh = mapLive ? new Set([...recent(mapTick), ...(mapExt ? recent(mapTickExt) : [])]).size : 0;
        const open = mapSocks.filter((w) => w.readyState === 1).length, quiet = Date.now() - mapStat.last > 60000;
        const relayQuiet = Date.now() - yRelayAt > 60000;
        const dayOnly = mapLive && !mapExt && yRelaySrc === 'toss-day';  // 데이마켓 값이 들어오는데 '정규장'으로 보는 중 (데이마켓은 시간외로 다룬다)
        const text = !mapLive ? '' : dayOnly ? '토스 데이마켓 값이 들어오는 중 — 보려면 오른쪽 \'시간외 포함\'을 고르세요'
            : fresh ? `● 실시간${yRelay ? (yRelaySrc === 'toss-day' ? ' (토스 데이마켓)' : yRelaySrc === 'toss-fb' ? ' (토스 예비)' : ' (NAS 경유)') : ''}${mapExt ? ' (시간외 포함)' : ''} · 1분 안에 바뀐 종목 ${fresh}`
            : yRelay ? (relayQuiet ? 'NAS 경유로 받기 시작하는 중 · 서버 갱신 값' : mapExt ? 'NAS 경유 · 거래 없음 · 마지막 값' : 'NAS 경유 · 정규장 밖 · 마지막 정규장 값')
            : !open ? `스트림 연결 안 됨 (열린 연결 0/${mapSocks.length} · 시도 ${mapStat.opens + mapStat.errors} · 끊김 ${mapStat.closes}) · 서버 갱신 값`
            : quiet ? `스트림 연결 ${open}/${mapSocks.length}인데 1분 동안 받은 것 없음 · 서버 갱신 값`
            : mapExt ? '거래 없음 · 마지막 값' : '정규장 밖 · 마지막 정규장 값 (서버 갱신)';  // 받는 것은 있는데 정규장 틱이 없을 때만 '정규장 밖'
        const tip = mapLive && yRelay ? `NAS가 대신 받는 중 (Yahoo 직접 연결은 쓰지 않음 — 10-27)\n마지막으로 받은 때 ${yRelayAt ? Math.round((Date.now() - yRelayAt) / 1000) + '초 전' : '아직 없음'}` : mapLive ? `지도 연결 ${mapSocks.map((w) => ['연결 중', '열림', '닫는 중', '닫힘'][w.readyState]).join(' · ')}\n열림 ${mapStat.opens} · 닫힘 ${mapStat.closes} · 오류 ${mapStat.errors} · 받은 메시지 ${mapStat.msgs}${mapStat.last ? ` (마지막 ${Math.round((Date.now() - mapStat.last) / 1000)}초 전)` : ''}\n시세 목록 스트림: ${stockWs && stockWs.readyState === 1 ? '열림' : '닫힘'} · 받는 곳 wss://streamer.finance.yahoo.com (브라우저 확장이 막으면 여기서 끊긴다)` : '';
        ['pmap-live', 'mapbig-live'].forEach((id) => { const el = $(id); if (!el || (id === 'pmap-live' && mapMkt !== 'us')) return; /* 한국 지도의 줄은 paintKrStatus 가 쓴다 */ if (el.textContent !== text) { el.textContent = text; el.className = fresh ? 'sub live' : 'sub'; } if (el.title !== tip) el.title = tip; });
    }

