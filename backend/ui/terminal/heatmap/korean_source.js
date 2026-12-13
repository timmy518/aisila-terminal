    function paintKrStatus() {
        const el = $('pmap-live'); if (!el || mapMkt === 'us') return;
        const i = krInfo || {}, toss = i.toss || null, t = i.ts ? hhmmss(new Date(i.ts * 1000)) : '';
        const fresh = krRows.length && i.live ? krRows.filter((r) => { const k = krTickAt.get(r.sym); return k && Date.now() - k.at < 60000; }).length : 0;
        const src = !toss ? '' : toss.ws ? `토스 체결 ${toss.ws}종목 · 나머지 현재가 ${toss.every}초 · ` : `토스 현재가 ${toss.every}초 · `;
        const tossOn = !!toss && (toss.ws > 0 || toss.rest === '받는 중' || String(toss.rest || '').includes('모두 실시간'));  // 서버가 지금 토스로 받는 중 (조용해서 1분 동안 바뀐 칸이 없어도)
        // i.fetchErr = 이 화면이 /kmap 을 못 받음 · i.error = 서버의 업종(토스 섹터) 다시 받기 오류 — 옛 업종 자료로 잘 그리므로 상태 줄엔 안 쓰고 풍선에만 (검토 지적)
        const text = !krRows.length ? '' : i.fetchErr ? `받지 못함 · 마지막 값 (${i.fetchErr})` : !i.live ? `장 마감 · 마지막 값${t ? ' (' + t + ')' : ''}`
            : fresh || tossOn ? `● 실시간 · ${src}1분 안에 바뀐 종목 ${fresh}` : `● 네이버 실시간 · 약 20초마다${t ? ' · ' + t + ' 기준' : ''}`;  // 토스가 멈추면 서버가 네이버 값으로 돌아가고(약 20초마다 새로워짐) 줄도 그렇게 적는다
        const tip = (!krRows.length || !i.live ? ''
            : toss ? `토스 실시간 연결로 받는 지도 종목 ${toss.ws}개 (체결마다)\n토스 현재가 조회 ${toss.rest_syms}종목 · ${toss.every}초마다 · ${toss.rest}${toss.fails && toss.error ? '\n마지막 오류 ' + toss.error : ''}\n네이버 값(약 20초)은 전일 종가·예비`
            : '네이버 조회만 (서버가 아직 실시간 판이 아님 — 컨테이너 재시작 전)') + (i.error && krRows.length ? (i.live ? '\n' : '') + '업종 자료 다시 받기 오류 (지난 업종 자료로 그림): ' + i.error : '');
        if (el.textContent !== text) el.textContent = text;
        el.className = i.live && krRows.length && !i.fetchErr ? 'sub live' : 'sub';
        if (el.title !== tip) el.title = tip;
    }
