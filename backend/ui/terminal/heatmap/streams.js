
    // 지도 페이지 실시간 (2026-10-27 사용자 "실시간 스트림에 묶어서 바로 바뀌게 고쳐"): 지도(또는 시장 페이지에서 연 큰 지도)가 보이는 동안 503종목을 Yahoo 스트림에 더 묶고,
    // 정규장 틱(장 구분 1)이 오면 그 종목의 가격과 1D·5D·20D를 바로 고친다. 그리기는 1초에 한 번까지. 시간외 틱은 사용자가 '시간외 포함'을 골랐을 때만 쓴다 (10-27 사용자 "시간외가격도 사용자가 별도 선택시 바꿔서 볼수있게")
    // — 그때 1D는 직전 정규장 종가 대비(시간외 등락), 정규장 틱은 늘 정규장 셈
    let mapLive = false, mapSocks = [], mapExt = store.get('mapExt', 'reg') === 'ext';
    const mapTick = new Map(), mapTickExt = new Map();  // 종목 -> { price, at } — 스트림에서 받은 정규장 가격 · 시간외 가격
    const mapStat = { opens: 0, closes: 0, errors: 0, msgs: 0, last: 0 };  // 지도 연결의 열림·닫힘·오류·받은 메시지 수 (틱이 안 올 때 까닭을 보여 주려고, 10-27)
    const MAP_PER_SOCK = 100;  // Yahoo 스트림은 한 연결에 앞의 100종목만 보낸다 (2026-10-27 실측: 503종목을 한 연결에 묶으면 100종목, 100종목씩 6연결이면 503종목 모두) → 지도는 따로 나눠 연다
    const mapWanted = () => !document.hidden && mapRows.length > 0 && ((onPage('map') && mapMkt === 'us') || !$('map-overlay').hidden);  // 지도 페이지에서 한국을 보는 동안은 미국 스트림을 닫는다 (10-28)
    function openMapSocks() {  // 시세 목록·테이프가 쓰는 연결(stockWs)은 그대로 두고, 지도 종목만 100개씩 따로 묶는다
        closeMapSocks();
        const syms = mapRows.map((r) => r.sym);
        for (let i = 0; i < syms.length; i += MAP_PER_SOCK) {
            const part = syms.slice(i, i + MAP_PER_SOCK);
            const open = () => {
                const ws = new WebSocket('wss://streamer.finance.yahoo.com/?version=2');
                ws.onopen = () => { mapStat.opens++; ws.send(JSON.stringify({ subscribe: part })); };
                ws.onmessage = (ev) => { mapStat.msgs++; mapStat.last = Date.now(); try { const msg = JSON.parse(ev.data); if (msg.type !== 'pricing') return; const tick = decodeTick(msg.message); if (tick.sym && tick.price > 0) onMapTick(tick); } catch (err) { /* 깨진 메시지는 버린다 */ } };
                ws.onerror = () => { mapStat.errors++; ws.close(); };
                ws.onclose = () => { mapStat.closes++; const k = mapSocks.indexOf(ws); if (k >= 0) setTimeout(() => { if (mapLive && mapSocks[k] === ws) mapSocks[k] = open(); }, 5000); };  // 끊기면 5초 뒤 그 묶음만 다시
                return ws;
            };
            mapSocks.push(open());
        }
    }
    function closeMapSocks() { const old = mapSocks; mapSocks = []; old.forEach((ws) => { ws.onclose = null; try { ws.close(); } catch (e) { /* 이미 닫힘 */ } }); }
    function mapApply(r, price, ext) {  // 기준 종가(전일·5일 전·20일 전)는 서버 자료에서 거꾸로 세어 두고 가격만 바꿔 등락률을 다시 셈. ext: 시간외 가격 → 1D는 서버 자료의 마지막 정규장 종가(c0) 대비
        if (r.b1 === undefined) { r.c0 = r.price; ['1', '5', '20'].forEach((n) => { const d = r['d' + n]; r['b' + n] = d == null || !(r.price > 0) ? null : r.price / (1 + d / 100); }); }
        r.price = price; r.ext = !!ext;
        ['1', '5', '20'].forEach((n) => { const b = n === '1' && ext ? r.c0 : r['b' + n]; if (b > 0) r['d' + n] = Math.round((price / b - 1) * 10000) / 100; });
    }
    function onMapTick(tick) {
        const regular = tick.hours === 1;  // proto3라 장 전(0)은 칸이 아예 오지 않는다 → 1이 아니면 시간외
        if (!regular && !mapExt) return;
        const r = mapBySym.get(tick.sym); if (!r) return;
        const last = mapTime.get(tick.sym) || 0;
        if (tick.time > 1e12) { if (tick.time < last) return; mapTime.set(tick.sym, tick.time); }  // Yahoo·Finnhub가 섞이므로 시각이 앞선(늦게 도착한) 값은 버린다
        (regular ? mapTick : mapTickExt).set(tick.sym, { price: tick.price, at: Date.now() });
        if (r.price !== tick.price || !!r.ext === regular) { mapApply(r, tick.price, !regular); queueTile(tick.sym); }
    }
