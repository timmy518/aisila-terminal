
    // ---- 종목 이름 풀이. TradingView의 심볼 찾기에서 고르는 이름(거래소:종목, 거래소-종목, CL1!)과 Yahoo 종목, 한글 이름을 우리가 받을 수 있는 출처로 바꾼다.
    // 주식·펀드·지수·선물·외환·미국 금리는 Yahoo(국내 종목은 네이버 실시간이 같이 붙는다), 암호화폐는 바이낸스, 경제 지표와 각국 금리는 FRED.
    // 값을 늦게 주는 종목은 차트 머리의 이름 옆에 (지연)이라고 적힌다.
    // 무기한 선물은 이름에 '무기한'을 붙이거나 .P로 적었을 때만 쓴다 — 거래소 상품과 값이 조금 달라서 말없이 바꿔 그리지 않는다 (사용자 지정)
    const flatName = (text) => String(text).toUpperCase().replace(/\s+/g, '');
    // [이름들, 거래소(hl: Hyperliquid, bnf: 바이낸스 선물), 종목, 표시 이름]. '금 무기한'처럼 적는다
    const PERP_FEED = [
        [['S&P500', 'SP500', 'S&P'], 'hl', 'xyz:SP500', 'S&P 500'], [['나스닥100', '나스닥'], 'hl', 'xyz:XYZ100', '나스닥 100'], [['닛케이', '닛케이225'], 'hl', 'xyz:JP225', '닛케이 225'], [['코스피200'], 'hl', 'xyz:KR200', '코스피 200'],
        [['금', 'GOLD'], 'bnf', 'XAUUSDT', '금'], [['은', 'SILVER'], 'bnf', 'XAGUSDT', '은'], [['WTI', '원유', '유가'], 'bnf', 'CLUSDT', 'WTI 유가'], [['브렌트', '브렌트유'], 'bnf', 'BZUSDT', '브렌트유'],
        [['천연가스'], 'bnf', 'NATGASUSDT', '천연가스'], [['구리'], 'bnf', 'COPPERUSDT', '구리']
    ];
    const PERP_BY_NAME = new Map(PERP_FEED.flatMap(([names, kind, sym, label]) => names.concat(label).map((n) => [flatName(n + '무기한'), { kind, sym, label }])));
