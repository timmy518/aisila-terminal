
    // ---------------------------------------------------------------- 실시간 차트: 공개 차트 라이브러리 KLineChart(아파치 2.0)에 우리가 받는 실시간 시세를 그린다. 지표와 그리기 도구가 들어 있다
    // 지난 봉은 서버(/api/mkt/candles, Yahoo)나 바이낸스에서 받고, 그 뒤는 Yahoo 스트림의 틱·바이낸스의 봉 흐름으로 마지막 봉을 고쳐 나간다

    const KLC_URL = 'https://unpkg.com/klinecharts@9.8.12/dist/umd/klinecharts.min.js';
    const TF_SEC = { 1: 60, 5: 300, 15: 900, 60: 3600, 240: 14400, D: 86400, W: 604800 }, TF_BINANCE = { 1: '1m', 5: '5m', 15: '15m', 60: '1h', 240: '4h', D: '1d', W: '1w' };
    // TradingView식 이름 가운데 Yahoo 종목으로 바로 옮길 수 있는 것
    const TV_MAP = { 'SP:SPX': '^GSPC', 'TVC:SPX': '^GSPC', 'NASDAQ:NDX': '^NDX', 'TVC:NDX': '^NDX', 'DJ:DJI': '^DJI', 'TVC:DJI': '^DJI', 'CBOE:VIX': '^VIX', 'TVC:VIX': '^VIX', 'TVC:DXY': 'DX-Y.NYB',
        'KRX:KOSPI': '^KS11', 'KRX:KOSDAQ': '^KQ11', 'TVC:NI225': '^N225', 'TVC:US10Y': '^TNX' };
    // 지표: 앞의 것들은 봉 위에 겹쳐 그리고, 뒤의 것들은 아래에 칸을 따로 낸다. 이름을 더 넣으면 고를 수 있다 (라이브러리에 든 것: AO AVP BIAS BRAR CR DMA EMV MTM PSY PVT SMA VR 등)
    const IND_MAIN = ['MA', 'EMA', 'BOLL', 'SAR', 'BBI'], IND_SUB = ['VOL', 'MACD', 'RSI', 'KDJ', 'CCI', 'WR', 'OBV', 'DMI', 'ROC', 'TRIX'];
    const IND_NAME = { MA: '이동평균', EMA: '지수이동평균', BOLL: '볼린저 밴드', SAR: '파라볼릭 SAR', BBI: '강세·약세 지수', VOL: '거래량', MACD: 'MACD', RSI: 'RSI', KDJ: '스토캐스틱(KDJ)', CCI: 'CCI', WR: '윌리엄스 %R', OBV: 'OBV', DMI: 'DMI', ROC: 'ROC', TRIX: 'TRIX' };
    const DRAW_TOOLS = [['segment', '선분'], ['rayLine', '반직선'], ['straightLine', '직선'], ['horizontalStraightLine', '수평선'], ['priceLine', '가격선'], ['verticalStraightLine', '수직선'], ['parallelStraightLine', '평행선'], ['priceChannelLine', '가격 채널'], ['fibonacciLine', '피보나치 되돌림']];
    const liveCharts = new Set();  // 지금 떠 있는 실시간 차트들 (지표를 바꾸면 모두에 적용한다)
    let klcReady = null, chartInds = ['MA', 'VOL'];
    try { chartInds = JSON.parse(store.get('chartInds', 'null')) || chartInds; } catch {}
    const loadKlc = () => (klcReady = klcReady || new Promise((done, fail) => { const n = document.createElement('script'); n.src = KLC_URL; n.onload = done; n.onerror = () => { klcReady = null; fail(new Error('차트 라이브러리를 받지 못했습니다')); }; document.head.appendChild(n); })
        .then(() => klinecharts.registerLocale('ko-KR', { time: '시각: ', open: '시: ', high: '고: ', low: '저: ', close: '종: ', volume: '거래량: ', turnover: '대금: ', change: '등락: ' })));
