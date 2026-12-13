
    // 서버가 모아 둔 새 값(구글·네이버 조회, Finnhub 건별 체결)을 끊임없이 이어 받는다. 요청은 새 값이 생길 때까지 서버가 붙잡고 있다가 돌려준다
    async function tradeLoop() {
        const nap = (ms) => new Promise((done) => setTimeout(done, ms));
        for (;;) {
            const charts = [...tickSubs.keys()].slice(0, 30);
            if (document.hidden || !(onPage('market') || charts.length || mapLive)) { tradeSeq = 0; await nap(2000); continue; }  // 지도가 보이는 동안에도 (큰 칸을 체결마다, 10-27)  // 숨겨 두었다 돌아오면 밀린 값을 다시 틀지 않고 지금부터 받는다
            try {
                const tape = onPage('market') && tapeKind() === 'kr' ? '&tape=kr' : '';  // 국내 테이프를 보는 중이면 서버가 국내 40종목도 받는다 (10-28)
                const data = await getJSON(`/api/mkt/trades?after=${tradeSeq}&syms=${encodeURIComponent(charts.join(','))}${tape}`);
                if (data.need || data.bad) { await nap(60000); continue; }  // 옛 서버 코드의 응답
                tradeSeq = data.seq; hubState = data.sources || {};
                data.rows.forEach(([sym, price, time, size, src]) => { try { onTrade(sym, price, time, size, src || 'f'); } catch (err) { console.warn(err); } });
            } catch (err) { await nap(/ 404$/.test(err.message) ? 60000 : 5000); }  // 404: 서버가 아직 옛 코드 (다시 켜기 전)
        }
    }
    function onTrade(sym, price, time, size, src) {
        if (!(price > 0) || !fresher(sym, time, src)) return;
        if (mapLive && src !== 'n') onMapTick({ sym, price, time, hours: usRegular(time) ? 1 : 0 });  // 지도 칸도 체결마다 (국내 네이버 값은 빼고)
        onTick(sym, price);
        const subs = tickSubs.get(sym);
        if (subs) subs.forEach((fn) => fn({ sym, price, time, size: src === 'g' ? 0 : size, src }));
        if (TAPE_STOCKS_KR[sym]) { krLiveAt = krSrcAt[src] = Date.now(); lastStock[sym] = price; return; }  // 국내 테이프 (10-28)
        if (!TAPE_STOCKS[sym]) return;
        tradeLiveAt = tapeSrcAt[src] = Date.now();
        tapeTick(sym, price);
    }
