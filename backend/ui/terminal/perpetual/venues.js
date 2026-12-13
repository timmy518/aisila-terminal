
    // ---------------------------------------------------------------- 무기한 선물: Binance 선물과 Hyperliquid의 무기한 선물 전부. 호가·체결은 브라우저가 거래소에서 직접 받는다 (서버를 거치지 않는다)

    // 맨 위에 고정하고 강조하는 주요 상품은 이 둘뿐이다. 나머지는 검색으로 찾는다
    const PERP_PIN = new Set(['bn:BTCUSDT', 'bn:ETHUSDT']);
    // 한글 이름: 목록에서 한글로 찾을 수 있게 붙여 두는 별칭 (예: '금' -> XAUUSDT). [이름, 거래소, 종목, 크립토면 1]
    const PERP_MAIN = [
        ['S&P 500', 'hl', 'xyz:SP500'], ['나스닥 100', 'hl', 'xyz:XYZ100'], ['닛케이 225', 'hl', 'xyz:JP225'], ['코스피 200', 'hl', 'xyz:KR200'],
        ['금', 'bn', 'XAUUSDT'], ['은', 'bn', 'XAGUSDT'], ['WTI 유가', 'bn', 'CLUSDT'], ['브렌트유', 'bn', 'BZUSDT'], ['천연가스', 'bn', 'NATGASUSDT'], ['구리', 'bn', 'COPPERUSDT'],
        ['유로/달러', 'hl', 'xyz:EUR'], ['파운드/달러', 'hl', 'xyz:GBP'], ['달러/엔', 'hl', 'xyz:JPY'],
        ['비트코인', 'bn', 'BTCUSDT', 1], ['이더리움', 'bn', 'ETHUSDT', 1], ['솔라나', 'bn', 'SOLUSDT', 1],
        ['엔비디아', 'bn', 'NVDAUSDT'], ['테슬라', 'bn', 'TSLAUSDT'], ['SK하이닉스', 'bn', 'SKHYNIXUSDT'], ['삼성전자', 'bn', 'SAMSUNGUSDT']
    ];
    const DV_VENUE = { bn: 'Binance', hl: 'Hyperliquid' };
    const BN_WS = 'wss://fstream.binance.com', BN_REST = 'https://fapi.binance.com/fapi/v1', HL_WS = 'wss://api.hyperliquid.xyz/ws', HL_REST = 'https://api.hyperliquid.xyz/info';
    const HL_DEXES = ['', 'xyz'];  // Hyperliquid의 기본 시장과 xyz 시장(지수·원자재·주식·FX)
    const DV_NOTE = '거래소 선물(CME 등)이 아니라 같은 가격을 따라가는 무기한 상품입니다 · 호가와 체결은 이 거래소 안의 것입니다';
