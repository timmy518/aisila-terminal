
    // 국내 종목 공매도 (12-08): 토스증권 Open API 의 공매도 동향(그날 공매도 거래량·거래대금·전체 거래 대비 비중)과 대차거래 동향 — 서버 /stock/{국내}/short (market.load_kr_short).
    // 받지 못하면 서버가 준 까닭(detail)을 그대로, 재시작 전 서버(국내 코드를 '형식' 400 으로 거절)면 재시작 안내를 보인다. 미국 종목은 위 rsRenderShort
    function rsFetchShortKr(mine, base) {
        fetch(base + '/short', { cache: 'no-store' }).then(async (res) => {
            if (res.status === 401) { location.href = '/login'; return; }
            const body = await res.json().catch(() => null);
            if (mine !== rsSeq) return;
            if (res.ok && body && body.kr) rs.short = body;
            else rs.shortErr = res.status === 400 && /형식/.test((body && body.detail) || '') ? '국내 공매도는 서버를 다시 시작한 뒤에 나옵니다'
                : (body && body.detail) || `공매도 자료를 받지 못했습니다 (${res.status})`;
            rsRenderShortKr();
        }).catch((err) => { if (mine === rsSeq) { rs.shortErr = '공매도 자료를 받지 못했습니다 (연결 실패)'; rsRenderShortKr(); } console.warn(err); });
    }
