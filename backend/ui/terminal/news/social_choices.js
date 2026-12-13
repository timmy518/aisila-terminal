
    // ---- 뉴스 탭 '소셜·OSINT' (10-27 사용자: "소셜 오픈소스 정보계정위주로해서 별도 하위탭 신설한뒤에 그부분에 대해서만 볼수있게해" · "텔레그램도 넣어" · "금융쪽도 … 트럼프의 트루스소셜이나 …" · "더 추가할수있는만큼")
    // 서버(market.py FEEDS_SOCIAL)가 Bluesky·트루스소셜·블로그 글을 모아 /api/mkt/news/social로 준다. 확인되지 않은 글·진영 선전이 섞이므로 뉴스 목록·시장 탭·속보·낱말 감시와 섞지 않고 여기서만 보인다.
    // 계정이 수천 곳이라 묶음·출처·찾는 말은 서버가 걸러 최신 1,000건만 준다(칩을 바꾸거나 찾는 말을 넣으면 다시 묻는다)
    const SOC_GRPS = [['all', '전체'], ['osint', '오픈소스 정보·분석'], ['alert', '공식 경보·군'], ['monitor', '감시'], ['figures', '주요 인물·당국'], ['finance', '금융·경제'], ['corp', '기업·빅테크'], ['media', '언론'], ['partisan', '진영 채널(선전 주의)']];
    const SOC_GRP_NAME = { osint: 'OSINT', alert: '경보·군', monitor: '감시', figures: '인물', finance: '금융', corp: '기업', media: '언론', partisan: '진영' };
    const SOC_PLATS = [['all', '전체'], ['bsky', 'Bluesky'], ['truth', '트루스소셜'], ['rss', '블로그·RSS']];
    const SOC_PLAT_NAME = { bsky: 'BS', truth: 'TS', rss: 'RSS' };
    // 번역은 화면에 띄워진 글만 (사용자 "화면에 띄워지는건들만 하도록해"): 처음 위쪽 150건, 내려 보다 번역된 끝에 가까워지면 150건씩 더 — 서버에 tr로 알린다
    const SOC_TR_STEP = 150;
    let nwView = store.get('nwView', 'news'), socAll = [], socCounts = {}, socGrp = store.get('socGrp2', 'osint,alert,monitor,figures,finance,corp'), socPlat = store.get('socPlat', 'all'), socQuery = '', socSoon = 0, socTyping = 0, socTr = SOC_TR_STEP, socScroll = 0;
