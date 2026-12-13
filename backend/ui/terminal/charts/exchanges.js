    const US_EXCHANGES = new Set(['NASDAQ', 'NYSE', 'AMEX', 'ARCA', 'NYSEARCA', 'BATS', 'CBOE', 'OTC']);
    // 거래소 -> Yahoo 종목의 꼬리표 (여럿이면 차례로 해 본다)
    const EX_SUFFIX = { KRX: ['.KS', '.KQ'], KOSDAQ: ['.KQ'], TSE: ['.T'], HKEX: ['.HK'], SSE: ['.SS'], SZSE: ['.SZ'], TWSE: ['.TW'], TPEX: ['.TWO'], LSE: ['.L'], LSIN: ['.IL'], XETR: ['.DE'], FWB: ['.F'], GETTEX: ['.MU'],
        EURONEXT: ['.PA', '.AS', '.BR', '.LS'], MIL: ['.MI'], BME: ['.MC'], SIX: ['.SW'], TSX: ['.TO'], TSXV: ['.V'], NEO: ['.NE'], ASX: ['.AX'], NSE: ['.NS'], BSE: ['.BO'], SGX: ['.SI'], IDX: ['.JK'], SET: ['.BK'], MYX: ['.KL'],
        BMFBOVESPA: ['.SA'], BMV: ['.MX'], OMXSTO: ['.ST'], OMXCOP: ['.CO'], OMXHEX: ['.HE'], OSL: ['.OL'], GPW: ['.WA'], TADAWUL: ['.SR'], JSE: ['.JO'], NZX: ['.NZ'], BIST: ['.IS'], TASE: ['.TA'], VIE: ['.VI'], ATHEX: ['.AT'] };
    // 선물 거래소 -> 특정 달 종목의 Yahoo 꼬리표 (CLZ2026 -> CLZ26.NYM). 이어 붙인 근월물(CL1!)은 꼬리표 없이 CL=F
    const FUT_SUFFIX = { NYMEX: '.NYM', COMEX: '.CMX', CBOT: '.CBT', CBOT_MINI: '.CBT', CME: '.CME', CME_MINI: '.CME', ICEUS: '.NYB' };
    const FUT_EX = new Set(Object.keys(FUT_SUFFIX).concat(['ICEEUR', 'EUREX', 'CFE']));
    const FUT_ROOT = { BRN: 'BZ' };  // TradingView의 선물 이름이 Yahoo와 다른 것
    const CRYPTO_EX = new Set(['BINANCE', 'BINANCEUS', 'COINBASE', 'BITSTAMP', 'KRAKEN', 'BYBIT', 'OKX', 'BITGET', 'MEXC', 'KUCOIN', 'GATEIO', 'GATE', 'HTX', 'BITFINEX', 'GEMINI', 'UPBIT', 'BITHUMB', 'CRYPTO', 'CRYPTOCOM', 'DERIBIT', 'PHEMEX', 'BINGX']);
    const OTHER_NS = ['FX', 'FX_IDC', 'OANDA', 'FOREXCOM', 'SAXO', 'PEPPERSTONE', 'FXCM', 'CAPITALCOM', 'ICMARKETS', 'EIGHTCAP', 'FXOPEN', 'IDC', 'ICE', 'BLACKBULL', 'VANTAGE', 'SKILLING', 'EASYMARKETS', 'TICKMILL',
        'SP', 'DJ', 'TVC', 'RUSSELL', 'NIKKEI', 'HSI', 'FTSE', 'INDEX', 'CRYPTOCAP', 'ECONOMICS', 'FRED', 'OPRA'];
    const KNOWN_EX = new Set([...US_EXCHANGES, ...Object.keys(EX_SUFFIX), ...FUT_EX, ...CRYPTO_EX, ...OTHER_NS]);
    const CCY = new Set('USD EUR JPY GBP AUD NZD CAD CHF CNH CNY KRW HKD SGD SEK NOK DKK MXN ZAR TRY INR BRL TWD THB IDR PHP MYR VND PLN CZK HUF ILS SAR AED RUB'.split(' '));
    const TYPE_KO = { EQUITY: '주식', ETF: 'ETF', MUTUALFUND: '펀드', INDEX: '지수', FUTURE: '선물', CURRENCY: '외환', CRYPTOCURRENCY: '암호화폐' };
