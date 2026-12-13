"""체결 테이프 종목표."""

# 화면은 Yahoo 실시간 스트림을 브라우저에서 직접 받는다. 스트림이 조용할 때만 이 경로를 몇 초 간격으로 조회한다.
# 종목 -> 구글 파이낸스 거래소 코드. terminal.html의 TAPE_STOCKS와 같은 목록이어야 한다
TAPE_STOCKS = {
    "NVDA": "NASDAQ", "AAPL": "NASDAQ", "MSFT": "NASDAQ", "AMZN": "NASDAQ", "GOOGL": "NASDAQ", "META": "NASDAQ", "AVGO": "NASDAQ",
    "TSLA": "NASDAQ", "BRK-B": "NYSE", "LLY": "NYSE", "JPM": "NYSE", "V": "NYSE", "WMT": "NASDAQ", "XOM": "NYSE", "ORCL": "NYSE",
    "NFLX": "NASDAQ", "COST": "NASDAQ", "AMD": "NASDAQ", "PLTR": "NASDAQ", "MU": "NASDAQ", "INTC": "NASDAQ", "CRM": "NYSE",
    "QCOM": "NASDAQ", "BAC": "NYSE", "KO": "NYSE", "DIS": "NYSE", "UBER": "NYSE", "COIN": "NASDAQ", "HOOD": "NASDAQ",
    "MSTR": "NASDAQ", "TSM": "NYSE", "ARM": "NASDAQ", "SMCI": "NASDAQ", "SOFI": "NASDAQ", "IONQ": "NYSE", "RKLB": "NASDAQ",
    "SPY": "NYSEARCA", "QQQ": "NASDAQ", "TQQQ": "NASDAQ", "SOXL": "NYSEARCA",
}

# 국내 체결 테이프 (10-28 사용자 "국내 주요주식들 체결현황을 보여주게끔"): 10-28 시가총액 순 코스피 1~32위 + 코스닥 1~4위 + KODEX 4. terminal.html 의 TAPE_STOCKS_KR 과 같은 목록이어야 한다.
# 화면이 국내 테이프를 볼 때만(/trades?tape=kr — 60초) 시세 줄(_watched)에 넣어 토스 국내 체결 웹소켓(trade:kr, 호출 한도 밖)과 네이버 2초 조회가 받는다
TAPE_STOCKS_KR = {
    "069500.KS": "KODEX 200", "122630.KS": "KODEX 레버리지", "252670.KS": "KODEX 200선물인버스2X", "229200.KS": "KODEX 코스닥150",
    "005930.KS": "삼성전자", "000660.KS": "SK하이닉스", "402340.KS": "SK스퀘어", "009150.KS": "삼성전기", "042700.KS": "한미반도체",
    "373220.KS": "LG에너지솔루션", "006400.KS": "삼성SDI", "086520.KQ": "에코프로", "247540.KQ": "에코프로비엠",
    "005380.KS": "현대차", "000270.KS": "기아", "012330.KS": "현대모비스",
    "207940.KS": "삼성바이오로직스", "068270.KS": "셀트리온", "196170.KQ": "알테오젠",
    "105560.KS": "KB금융", "055550.KS": "신한지주", "086790.KS": "하나금융지주", "316140.KS": "우리금융지주", "138040.KS": "메리츠금융지주", "032830.KS": "삼성생명", "000810.KS": "삼성화재",
    "329180.KS": "HD현대중공업", "012450.KS": "한화에어로스페이스", "034020.KS": "두산에너빌리티", "010120.KS": "LS ELECTRIC",
    "035420.KS": "NAVER", "277810.KQ": "레인보우로보틱스",
    "005490.KS": "POSCO홀딩스", "010130.KS": "고려아연", "096770.KS": "SK이노베이션", "011200.KS": "HMM",
    "028260.KS": "삼성물산", "034730.KS": "SK", "066570.KS": "LG전자", "033780.KS": "KT&G",
}
