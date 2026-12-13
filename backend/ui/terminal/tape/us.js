
    // ---------------------------------------------------------------- 체결 테이프: 미국 장이 열려 있으면 주식, 닫혀 있으면 크립토

    // 미국주식 테이프 종목. 서버(market.py)의 TAPE_STOCKS와 같은 목록이어야 한다
    const TAPE_STOCKS = {
        NVDA: '엔비디아', AAPL: '애플', MSFT: '마이크로소프트', AMZN: '아마존', GOOGL: '구글', META: '메타', AVGO: '브로드컴', TSLA: '테슬라',
        'BRK-B': '버크셔', LLY: '일라이 릴리', JPM: 'JP모건', V: '비자', WMT: '월마트', XOM: '엑슨모빌', ORCL: '오라클', NFLX: '넷플릭스',
        COST: '코스트코', AMD: 'AMD', PLTR: '팔란티어', MU: '마이크론', INTC: '인텔', CRM: '세일즈포스', QCOM: '퀄컴', BAC: '뱅크오브아메리카',
        KO: '코카콜라', DIS: '디즈니', UBER: '우버', COIN: '코인베이스', HOOD: '로빈후드', MSTR: '스트래티지', TSM: 'TSMC', ARM: 'ARM',
        SMCI: '슈퍼마이크로', SOFI: '소파이', IONQ: '아이온큐', RKLB: '로켓랩', SPY: 'S&P500 ETF', QQQ: '나스닥100 ETF', TQQQ: '나스닥 3배', SOXL: '반도체 3배'
    };
    // 테이프에 띄우는 순서: 묶음별로 차례로 돈다. 묶음 이름은 순서를 정하는 데만 쓰고 화면에는 띄우지 않는다 (TAPE_STOCKS에 있는데 여기 빠진 종목은 맨 끝에 붙는다)
    const TAPE_GROUPS = [
        ['지수 ETF', ['SPY', 'QQQ', 'TQQQ', 'SOXL']],
        ['빅테크', ['NVDA', 'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'AVGO', 'TSLA']],
        ['반도체', ['AMD', 'MU', 'INTC', 'QCOM', 'TSM', 'ARM', 'SMCI']],
        ['소프트웨어 · 플랫폼', ['ORCL', 'CRM', 'NFLX', 'PLTR', 'UBER', 'DIS']],
        ['금융 · 크립토 관련', ['BRK-B', 'JPM', 'V', 'BAC', 'COIN', 'HOOD', 'SOFI', 'MSTR']],
        ['소비 · 헬스 · 에너지', ['WMT', 'COST', 'KO', 'LLY', 'XOM']],
        ['성장 테마', ['IONQ', 'RKLB']]
    ];
    { const listed = new Set(TAPE_GROUPS.flatMap(([, syms]) => syms)), rest = Object.keys(TAPE_STOCKS).filter((sym) => !listed.has(sym)); if (rest.length) TAPE_GROUPS.push(['그 밖', rest]); }
    const TAPE_ORDER = TAPE_GROUPS.flatMap(([, syms]) => syms.filter((sym) => TAPE_STOCKS[sym]));
    const lastStock = {}, tapePrev = {}, tapeShown = {};  // 종목 -> 마지막 가격 / 등락률의 기준(전일 종가) / 테이프에 마지막으로 띄운 가격
    let stockRows = [], stockTickAt = 0, stockOpenAt = 0, tapeFallbackAt = 0, tapeSeedAt = 0, tapeAt = 0, tapeSource = '', cryptoLive = false, tapeMode = store.get('tapeMode', 'auto');
