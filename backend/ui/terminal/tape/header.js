    const bootAt = Date.now();

    function updateTapeHead() {
        const kind = tapeKind(), status = $('tape-status'), session = marketStatus()[0];
        if ($('tape').dataset.kind !== kind) { $('tape').dataset.kind = kind; tapeDirty = true; }
        const krSes = kind === 'kr' ? krSession() : '';
        $('tape-title').textContent = kind === 'stock' ? `미국주식 · ${session}${session === '휴장' ? '' : ' LIVE'}` : kind === 'kr' ? `국내주식 · ${krSes}` : '크립토 체결';
        const [text, live] = kind === 'crypto' ? (cryptoLive ? ['● 바이낸스 실시간', true] : ['재연결 중', false])
            : kind === 'kr' ? (krSupported === false ? ['서버를 다시 켠 뒤 쓸 수 있습니다', false]
                : Date.now() - krLiveAt < 60000 ? [`● 실시간 · ${liveNames(krSrcAt) || '토스 체결'}`, true]
                : krSes === '정규장' ? ['연결 중', false] : ['장 닫힘 · 마지막 가격', false])
            : session === '휴장' ? ['장 닫힘 · 마지막 가격', false]
            : tapeSource === 'stream' ? [`● 실시간 · ${liveNames(tapeSrcAt) || 'Yahoo'}`, true]
            : tapeSource === 'google' ? ['● 스트림 끊김 · Google 5초 갱신', true]
            : tapeSource === 'yahoo' ? ['● Yahoo 15초 갱신', true] : ['연결 중', false];
        status.textContent = text;
        status.title = kind === 'stock' ? Object.entries(hubState).map(([name, state]) => `${name}: ${state}`).join(' / ')  // 출처별 상태
            : kind === 'kr' ? '토스 국내 체결(웹소켓, 종목마다 1초에 한 번으로 묶음) · 네이버 2초 조회(예비)' : '';
        status.className = 'sub ' + (live ? 'live' : 'dead');
    }
