    // 대표 업종 고르기 (10-28 실제 자료로 손봄): 토스 섹터는 제품·테마로 겹친다(국내 690종목이 중분류 둘 이상). 서버의 첫 규칙(시총 합이 큰 중분류)은 큰 업종으로 쏠렸다
    // — KB금융·신한지주 → 보험, 삼성SDI → 반도체부품소재, HD현대중공업 → 건설사, NAVER → 온라인쇼핑. 그래서 화면에서 후보(cands: 대분류·중분류·종목 수·시총 합)로 다시 고른다:
    // 종목 4개 이상인 중분류 가운데 가장 작은 것(같으면 시총 합이 큰 것) — 1~3종목짜리는 그 회사 하나의 칸이 되기 쉬워 뺀다(삼성전자 → 스마트폰제조 1종목).
    // 반도체장비·반도체부품소재가 후보에 있으면 디스플레이 쪽은 뺀다(장비주가 디스플레이장비로 갔다). 그래도 어색한 큰 종목은 KR_SECTOR_FIX 로 정해 둔다(종목코드 → 대분류·중분류)
    const KR_PREFER = { '디스플레이장비': '반도체장비', '디스플레이부품소재': '반도체부품소재' };
    const KR_SECTOR_FIX = {
        '402340': ['지주사', '지주사'],          // SK스퀘어 (후보: 온라인쇼핑·음원·소프트웨어 — 투자 지주사)
        '180640': ['지주사', '지주사'],          // 한진칼 (후보: 소프트웨어·호텔·여행·부동산)
        '028260': ['건설', '건설사'],            // 삼성물산 (규칙으론 무역)
        '066570': ['가전제품', '생활가전'],      // LG전자 (규칙으론 컴퓨터와 주변기기)
        '010120': ['전력에너지', '전기설비'],    // LS ELECTRIC (규칙으론 구리)
        '003670': ['배터리', '배터리소재'],      // 포스코퓨처엠 (규칙으론 화학원료)
        '047050': ['유통', '무역'],              // 포스코인터내셔널 (규칙으론 가스판매)
        '028300': ['바이오', '바이오신약'],      // HLB (규칙으론 조선기자재 — 옛 구명정 회사라 남아 있음)
        '357780': ['반도체', '반도체부품소재']   // 솔브레인 (규칙으론 배터리소재)
    };
    function krAssign(r) {
        const fix = KR_SECTOR_FIX[r.sym];
        if (fix) { r.sector = fix[0]; r.ind = fix[1]; return; }
        let cs = r.cands || [];
        if (!cs.length) return;  // 중분류가 없는 종목은 서버가 정한 대분류(또는 기타) 그대로
        cs = cs.filter((c) => !(KR_PREFER[c[1]] && cs.some((d) => d[1] === KR_PREFER[c[1]])));
        const big = cs.filter((c) => c[2] >= 4);
        const pick = (big.length ? big : cs).reduce((a, b) => (b[2] < a[2] || (b[2] === a[2] && b[3] > a[3]) ? b : a));
        r.sector = pick[0]; r.ind = pick[1];
    }
    // 지도 페이지를 보는 동안만: 장중이거나 업종을 받는 중이면 10초, 못 받았으면 1분, 그 밖엔 5분마다 다시 받는다
    const krTick = async () => {
        if (mapMkt === 'us') return;
        const i = krInfo, gap = !i ? 0 : i.fetchErr && !krRows.length ? 60000 : i.building || i.live ? 10000 : i.error && !(i.rows || []).length ? 60000 : 300000;
        if (Date.now() - krAt >= gap - 500) await loadKrMap();
    };

    function setSectorTf(tf) {
        sectorTf = tf;
        ['heat-tf', 'map-tf', 'pmap-tf'].forEach((id) => chips(id, [['d1', '1D'], ['d5', '5D'], ['d20', '20D']], sectorTf, setSectorTf));  // 세 군데 버튼을 같이 맞춘다
        renderHeat();
    }
