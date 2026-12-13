
    // 고른 상품이 Binance면 체결·기준가격 연결과 호가 연결을 따로 연다 (Binance가 주소를 나눠 놓았다)
    function dvOpenSel() {
        dvClose('bnTrade'); dvClose('bnBook');
        const key = dvKey(), sym = dvItem.sym;
        if (dvItem.venue === 'bn') {
            const s = sym.toLowerCase();
            dvOpen('bnTrade', `${BN_WS}/market/stream?streams=${s}@aggTrade/${s}@markPrice@1s`, (m) => {
                const d = m.data;
                if (!d || key !== dvKey()) return;
                if (d.e === 'aggTrade') dvTrade(key, d.T, d.p, +d.q, !d.m);
                else if (d.e === 'markPriceUpdate') { Object.assign(dvQ(key), { mark: +d.p, index: +d.i, funding: +d.r, nextFunding: d.T }); dvDirty.stats = true; }
            });
            dvOpen('bnBook', `${BN_WS}/public/stream?streams=${s}@depth20@100ms`, (m) => {
                const d = m.data;
                if (d && d.e === 'depthUpdate' && key === dvKey()) dvSetBook(d.b, d.a);
            });
            dvBackfill(sym, key);
        }
        hlSync();
    }

    // '주요' 테이프: 주요 상품 가운데 Binance 것의 체결을 한 연결로 받는다 (Hyperliquid 쪽은 hlSync가 맡는다)
    function dvOpenAll() {
        dvClose('bnAll');
        if (dvTapeMode !== 'all') return;
        const syms = [...dvById.values()].filter((item) => item.main && item.venue === 'bn').map((item) => item.sym.toLowerCase() + '@aggTrade');
        dvOpen('bnAll', `${BN_WS}/market/stream?streams=${syms.join('/')}`, (m) => {
            const d = m.data;
            if (!d || d.e !== 'aggTrade' || 'bn:' + d.s === dvKey()) return;  // 고른 상품은 bnTrade 연결이 이미 넣는다
            dvTrade('bn:' + d.s, d.T, d.p, +d.q, !d.m);
        });
    }

