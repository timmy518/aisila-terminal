    // ---------------------------------------------------------------- 옵션 자료 열쇠 칸 (12-08 — 파생 탭·리서치 옵션 요약의 출처. 서버 market.py → 암호화 볼트, 넣은 값은 다시 보여 주지 않는다)
    const OPT_KEY_ROWS = [['marketdata_token', 'MarketData.app 토큰', 'marketdata.app 무료 가입 → 대시보드의 API 토큰'], ['alpaca_key_id', 'Alpaca Key ID', '모의계좌(Paper Trading) API 키 — PK…'],
        ['alpaca_secret', 'Alpaca Secret Key', '모의계좌 Secret Key'], ['tradytics_key', 'Tradytics API 키', 'tradytics.com/developer/keys 의 키']];
    let optState = null, optMsg = '', optArm = '';  // optState: null 읽는 중 · false 서버에 아직 없음(다시 켜기 전) · 상태 / optArm: 한 번 더 누르면 지울 열쇠
