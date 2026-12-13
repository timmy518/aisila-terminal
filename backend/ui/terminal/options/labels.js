
    // ---------------------------------------------------------------- 파생 탭: 미국 상장 옵션. 서버가 모은 체인(12-08부터 MarketData.app 등 — 위 optFetch)을 받아 지표는 화면에서 계산한다

    // 출처·기준 표시 (12-08). 예전 서버(CBOE)는 source 가 없다
    function optBasis(d) {
        if (!d.source) return `${d.asof || ''} UTC 기준`;
        if (d.source === 'OCC') return 'OCC 미결제약정만';
        const when = d.live ? '장중 15분 지연' : d.session ? `${monthDay(d.session)} 장 마감 기준` : '';
        return [d.source, when, d.source === 'Alpaca' ? '참고 호가' : ''].filter(Boolean).join(' · ');
    }
    function optTip(d) {  // 머리줄에 마우스를 올리면: 메모 · 채운 것 · 거쳐 온 출처
        const f = d.fill || {}, filled = [f.oi ? `미결제약정 ${f.oi}건 OCC 값` : '', f.iv ? `IV ${f.iv}건 호가로 계산` : '', f.greeks ? `그릭스 ${f.greeks}건 계산` : ''].filter(Boolean);
        const state = { ok: '받음', skip: '건너뜀', fail: '실패' };
        return [d.note || '', filled.length ? '채운 것: ' + filled.join(' · ') : '', ...(d.tried || []).map((t) => `${t.src}: ${state[t.state] || t.state}${t.why ? ' — ' + t.why : ''}`)].filter(Boolean).join('\n');
    }
    function optNextText(sec) {  // 다음 자료가 나오는 때 (이 브라우저 시각)
        if (!sec) return '';
        const t = new Date(sec * 1000), today = new Date();
        return t.toDateString() === today.toDateString() ? hhmm(t) : `${t.getMonth() + 1}/${t.getDate()} ${hhmm(t)}`;
    }
    const optVolWord = (d) => d.live || !d.source ? '오늘 거래량' : d.session ? `${monthDay(d.session)} 거래량` : '거래량';
    const optWarn = (d) => d.partial && d.partial.length ? `<em>${esc(d.partial.join('·'))} 없음 — 열쇠를 넣으면 채워집니다<button type="button" class="chip" data-opkeys="1">열쇠 넣기</button></em>` : '';

