    // Yahoo에 없는 각국 금리와 경제 지표 -> FRED 코드 (일별·월별 자료. 랩 탭과 같은 통로로 받는다)
    const TV_FRED = { KR10Y: 'IRLTLT01KRM156N', JP10Y: 'IRLTLT01JPM156N', DE10Y: 'IRLTLT01DEM156N', GB10Y: 'IRLTLT01GBM156N', FR10Y: 'IRLTLT01FRM156N', IT10Y: 'IRLTLT01ITM156N', CA10Y: 'IRLTLT01CAM156N', AU10Y: 'IRLTLT01AUM156N',
        US01MY: 'DGS1MO', US06MY: 'DGS6MO', US01Y: 'DGS1', US03Y: 'DGS3', US07Y: 'DGS7', US20Y: 'DGS20',
        USCPI: 'CPIAUCSL', USCCPI: 'CPILFESL', USUR: 'UNRATE', USINTR: 'DFEDTARU', USGDP: 'GDP', USNFP: 'PAYEMS', USM2: 'M2SL', USPCEPI: 'PCEPI', USPPI: 'PPIACO' };
    // 값이 늦게 오고 드문드문 바뀌는 선물·지수 <-> 같은 것을 따라가는 무기한 선물(체결마다 움직인다). 차트 칸 머리의 단추로 오간다 (기본은 실제 상품 — 사용자가 누를 때만 바뀐다)
    const PERP_OF = { 'ES=F': 'S&P500 무기한', '^GSPC': 'S&P500 무기한', 'NQ=F': '나스닥100 무기한', '^NDX': '나스닥100 무기한', 'NKD=F': '닛케이 무기한', '^N225': '닛케이 무기한', '^KS200': '코스피200 무기한',
        'GC=F': '금 무기한', 'SI=F': '은 무기한', 'CL=F': 'WTI 무기한', 'BZ=F': '브렌트 무기한', 'NG=F': '천연가스 무기한', 'HG=F': '구리 무기한' };
    const FUTURE_OF = { 'xyz:SP500': 'ES=F', 'xyz:XYZ100': 'NQ=F', 'xyz:JP225': 'NKD=F', 'xyz:KR200': '^KS200', XAUUSDT: 'GC=F', XAGUSDT: 'SI=F', CLUSDT: 'CL=F', BZUSDT: 'BZ=F', NATGASUSDT: 'NG=F', COPPERUSDT: 'HG=F' };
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
