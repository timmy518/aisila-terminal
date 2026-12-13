
    // ---------------------------------------------------------------- 뉴스 탭: 주제와 관계없이 모든 속보와 실시간 뉴스
    // 시장 탭은 증시와 관련된 것만 보여주고, 여기서는 서버가 모은 기사를 전부 본다 (연예·스포츠, 국내 일반 기사 포함. 일정·운세·날씨 같은 안내와 상품 홍보만 빠진다)
    const NW_CATS = [['all', '전체'], ['market', '증시·경제'], ['crypto', '크립토'], ['war', '전쟁·외교'], ['politics', '정치'], ['general', '일반'], ['soft', '연예·스포츠'], ['traffic', '교통사고']];
    const NW_CAT_NAME = { market: '증시·경제', crypto: '크립토', war: '전쟁·외교', politics: '정치', general: '일반', soft: '연예·스포츠', traffic: '교통사고' };  // 교통사고: '○○고속도로 … 사고 처리중' 같은 도로 돌발 속보
    let newsAll = [], nwCat = store.get('nwCat', 'all'), nwLang = store.get('nwLang', 'all'), nwBrkCat = store.get('nwBrkCat', 'all'), nwBrkLang = store.get('nwBrkLang', 'all'), nwHours = store.get('nwHours', '12'), nwQuery = '', nwSoon = 0, nwShow = 600;
