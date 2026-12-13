    // 값이 늦게 오고 드문드문 바뀌는 선물·지수 <-> 같은 것을 따라가는 무기한 선물(체결마다 움직인다). 차트 칸 머리의 단추로 오간다 (기본은 실제 상품 — 사용자가 누를 때만 바뀐다)
    const PERP_OF = { 'ES=F': 'S&P500 무기한', '^GSPC': 'S&P500 무기한', 'NQ=F': '나스닥100 무기한', '^NDX': '나스닥100 무기한', 'NKD=F': '닛케이 무기한', '^N225': '닛케이 무기한', '^KS200': '코스피200 무기한',
        'GC=F': '금 무기한', 'SI=F': '은 무기한', 'CL=F': 'WTI 무기한', 'BZ=F': '브렌트 무기한', 'NG=F': '천연가스 무기한', 'HG=F': '구리 무기한' };
    const FUTURE_OF = { 'xyz:SP500': 'ES=F', 'xyz:XYZ100': 'NQ=F', 'xyz:JP225': 'NKD=F', 'xyz:KR200': '^KS200', XAUUSDT: 'GC=F', XAGUSDT: 'SI=F', CLUSDT: 'CL=F', BZUSDT: 'BZ=F', NATGASUSDT: 'NG=F', COPPERUSDT: 'HG=F' };
