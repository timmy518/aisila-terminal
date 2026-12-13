
    // ---------------------------------------------------------------- 지도 페이지: 한국 (10-28 사용자 "한국쪽 주식도 동일한 형식으로 볼수있게" → "코스피200 코스닥150에 대해서 일단 각각 만들어봐")
    // 서버 kr_map.py: 지수 명단은 운용사 ETF 구성 종목(KODEX 200·KODEX 코스닥150)으로 받은 실제 구성 종목 — 못 받으면 시가총액 상위 200·150 근사(응답 basis) · 업종은 토스 섹터(대분류 > 중분류) · 칸 크기는 토스 시가총액
    // · 가격·1D는 네이버 실시간(장중엔 서버가 10초 보관) · 5D·20D는 Yahoo 일봉. 칸 그리기·색·1D/5D/20D 단추는 미국 지도와 같이 쓴다
    // · 장중 실시간(11-06 사용자 「토스쪽에서 받는값으로 실시간갱신」 → 토스 한도 확인 뒤 「진행해」): 지도를 보는 동안 서버(kr_map·toss)가 시가총액 큰 종목은 토스 실시간 연결(체결마다)로,
    //   나머지는 토스 현재가 3초 조회로 받아 지도 전용 줄(/api/mkt/kmap/ticks)에 넣는다 → krLoop → onKrRow 가 그 칸만 고친다(미국 지도처럼 글자색이 잠깐 물듦).
    //   /trades 와 따로다 — /trades 를 부르면 서버의 네이버 2초·구글·Finnhub 수집이 깨어나 네이버 부하가 늘었다(검토 지적). 10초마다 받는 /kmap 은 기준값(오늘 기준 종가 b1·b5·b20)·예비
    const MAP_NOTE = { us: 'S&P 500 · 칸 크기는 지수 내 비중 · 정규장 실시간', k200: '코스피 시가총액 상위 200 (코스피 200 근사) · 칸 크기는 시가총액 비중 · 업종은 토스 분류',
        q150: '코스닥 시가총액 상위 150 (코스닥 150 근사) · 칸 크기는 시가총액 비중 · 업종은 토스 분류' };
    let mapMkt = store.get('mapMkt', 'us'), krRows = [], krInfo = null, krAt = 0, krBusy = false;
    const krBySym = new Map();
    if (!MAP_NOTE[mapMkt]) mapMkt = 'us';
    function paintMapNote() {  // 설명 줄: 서버가 실제 구성 종목으로 그렸으면(basis.kind 'real') 운용사 명단·기준일, 근사거나 옛 서버면 MAP_NOTE(풍선에 까닭), 받기 전엔 시장 이름만
        const el = $('pmap-sub'), b = mapMkt !== 'us' && krInfo ? krInfo.basis : null, name = mapMkt === 'k200' ? '코스피 200' : '코스닥 150';
        el.textContent = mapMkt !== 'us' && !krInfo ? name + ' · 칸 크기는 시가총액 비중 · 업종은 토스 분류'
            : b && b.kind === 'real' ? `${name} 구성 종목 ${b.n}개${b.listed > b.n ? ` (명단 ${b.listed}개 중 ${b.listed - b.n}개 못 그림)` : ''} · ${b.src} 구성 종목${b.date ? ' ' + b.date + ' 기준' : ''} · 칸 크기는 시가총액 비중 · 업종은 토스 분류`
            : MAP_NOTE[mapMkt];
        el.title = !b ? '' : b.kind === 'real' ? (b.error ? '구성 종목 다시 받기 오류 — 받아 둔 명단으로 그림: ' + b.error : '') : '근사인 까닭: ' + (b.why || '');
    }
