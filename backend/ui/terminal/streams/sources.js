
    // ---------------------------------------------------------------- 주식·지수·환율 실시간 틱 (브라우저가 Yahoo 스트림에 직접 연결)

    let stockWs = null, streamBase = [], tradeSeq = 0, tradeLiveAt = 0, hubState = {};
    const tickT = {};      // 종목 -> 지금까지 쓴 값 가운데 가장 새로운 시각(ms)
    const tapeSrcAt = {};  // 출처 -> 체결 테이프에 값을 준 마지막 때
    const SRC_NAMES = { y: 'Yahoo', g: '구글', f: 'Finnhub 체결', n: '네이버', t: '토스 체결' };  // t: 토스 국내 종목 실시간 체결 (10-27)
    const liveNames = (at) => Object.keys(SRC_NAMES).filter((k) => Date.now() - (at[k] || 0) < 60000).map((k) => SRC_NAMES[k]).join(' · ');

    // 같은 종목의 값이 여러 출처(Yahoo 스트림, 구글, 네이버, Finnhub 체결)에서 온다. 시각이 지금까지 쓴 것보다 새로운 값만 쓴다 —
    // 늦게 도착한 옛 값이 새 값을 덮어 가격이 왔다 갔다 하지 않게. 구글은 초 단위 시각이라 같은 시각이면 버린다 (이미 받은 체결이다)
    function fresher(sym, time, src) {
        if (!(time > 1e12)) return true;  // 시각이 없는 값은 그대로 쓴다
        const last = tickT[sym] || 0;
        if (src === 'g' ? time <= last : time < last) return false;
        tickT[sym] = time;
        return true;
    }
