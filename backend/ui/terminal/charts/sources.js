    // 종목 칸을 눌렀을 때 먼저 보여주는 보기 (여기 없는 것도 직접 적거나 검색하면 된다)
    const CHART_HINTS = [['NVDA', '엔비디아'], ['SOXX', '반도체 ETF'], ['^GSPC', 'S&P 500 지수'], ['ES=F', 'S&P 500 선물'], ['NQ=F', '나스닥 100 선물'], ['CL=F', 'WTI 원유 선물'], ['GC=F', '금 선물'], ['NG=F', '천연가스 선물'],
        ['^VIX', 'VIX'], ['^TNX', '미 국채 10년 금리'], ['DX-Y.NYB', '달러지수'], ['KRW=X', '달러/원'], ['^KS11', '코스피'], ['005930.KS', '삼성전자'], ['^N225', '닛케이 225'], ['BTCUSDT', '비트코인'],
        ['S&P500 무기한', 'S&P 500 무기한 선물 (실시간 · 24시간)'], ['금 무기한', '금 무기한 선물 (실시간 · 24시간)'], ['WTI 무기한', 'WTI 유가 무기한 선물 (실시간 · 24시간)']];

    function chartFeed(symbol) {
        const text = symbol.trim(), flat = flatName(text);
        const yahoo = (sym, alts) => ({ kind: 'yahoo', sym, alts: (alts || []).map((x) => ({ kind: 'yahoo', sym: x })) });
        const none = (why) => ({ kind: 'none', sym: text, why });
        if (PERP_BY_NAME.has(flat)) return PERP_BY_NAME.get(flat);
        if (/^BN:/.test(flat)) return { kind: 'bnf', sym: flat.slice(3) };
        if (/^HL:/i.test(text)) return { kind: 'hl', sym: text.slice(3).trim() };  // Hyperliquid 이름은 대소문자를 가린다 (xyz:SP500)
        if (TV_MAP[flat]) return yahoo(TV_MAP[flat]);
        if (ALIAS.has(flat)) return chartFeed(ALIAS.get(flat));
        let ex = '', raw = flat;
        const m = flat.match(/^([A-Z_0-9]{2,12})[:\-](.+)$/);  // 거래소:종목, 또는 TradingView 주소에 쓰이는 거래소-종목
        if (m && (flat.includes(':') || KNOWN_EX.has(m[1]))) { ex = m[1]; raw = m[2]; }
        // 경제 지표, Yahoo에 없는 금리
        if (ex === 'FRED') return { kind: 'lab', sym: 'fred:' + raw };
        if (ex === 'ECONOMICS' || (ex === 'TVC' && TV_FRED[raw] && !TV_YAHOO[raw])) return TV_FRED[raw] ? { kind: 'lab', sym: 'fred:' + TV_FRED[raw] } : none('이 경제 지표는 아직 무료 출처에 이어 두지 않았습니다 (FRED 코드를 알면 FRED:코드로 적으면 됩니다)');
        if (ex === 'CRYPTOCAP') return none('TradingView가 직접 계산하는 지수라 무료 출처가 없습니다');
        // 암호화폐
        if (/USDT(\.P|PERP)$/.test(raw)) return { kind: 'bnf', sym: raw.replace(/\.P$|PERP$/, '') };
        if (!ex || CRYPTO_EX.has(ex)) {
            if (/^[A-Z0-9]{2,12}USDT$/.test(raw)) return { kind: 'binance', sym: raw, alts: [{ kind: 'yahoo', sym: raw.replace(/USDT$/, '-USD') }] };
            if (ex && /^[A-Z0-9]{2,10}USDC?$/.test(raw)) { const base = raw.replace(/USDC?$/, '').replace(/^XBT$/, 'BTC'); return { kind: 'binance', sym: base + 'USDT', alts: [{ kind: 'yahoo', sym: base + '-USD' }] }; }
            if (ex && /^[A-Z0-9]{2,10}KRW$/.test(raw)) return yahoo(raw.replace(/KRW$/, '-KRW'));
        }
        // 선물: CL1!(가장 가까운 달), 거래소:CL, 거래소:CLZ2026(특정 달)
        let f = raw.match(/^([A-Z0-9]{1,4})1!$/);
        if (f) return yahoo((FUT_ROOT[f[1]] || f[1]) + '=F');
        if (/^[A-Z0-9]{1,4}[2-9]!$/.test(raw)) return none('둘째 달부터의 이어 붙인 선물은 무료 출처가 없습니다 — CL1!이나 NYMEX:CLZ2026처럼 적어 주세요');
        f = raw.match(/^([A-Z0-9]{1,3})([FGHJKMNQUVXZ])(?:20)?(\d\d)$/);
        if (f && FUT_SUFFIX[ex]) return yahoo(`${FUT_ROOT[f[1]] || f[1]}${f[2]}${f[3]}${FUT_SUFFIX[ex]}`);
        if (FUT_EX.has(ex) && /^[A-Z0-9]{1,4}$/.test(raw)) return yahoo((FUT_ROOT[raw] || raw) + '=F');
        // 미국 주식 옵션: OPRA:AAPL261218C200.0 -> AAPL261218C00200000
        f = raw.match(/^([A-Z]{1,6})(\d{6})([CP])(\d+(?:\.\d+)?)$/);
        if (f && (ex === 'OPRA' || !ex)) return yahoo(/^\d{8}$/.test(f[4]) ? raw : `${f[1]}${f[2]}${f[3]}${String(Math.round(parseFloat(f[4]) * 1000)).padStart(8, '0')}`);
        // 지수, 지수·원자재 CFD, 금리
        const stockEx = US_EXCHANGES.has(ex) || !!EX_SUFFIX[ex];
        if (stockEx ? TV_INDEX[raw] && !/^\d+$/.test(raw) : TV_YAHOO[raw]) return yahoo(TV_YAHOO[raw]);
        // 외환
        if (!stockEx && /^[A-Z]{6}$/.test(raw) && CCY.has(raw.slice(0, 3)) && CCY.has(raw.slice(3))) return yahoo(raw.startsWith('USD') ? raw.slice(3) + '=X' : raw + '=X');
        // 주식·펀드
        if (US_EXCHANGES.has(ex)) return yahoo(raw.replace('.', '-'));
        if (EX_SUFFIX[ex]) { const code = ex === 'HKEX' && /^\d{1,4}$/.test(raw) ? raw.padStart(4, '0') : raw.replace(/\.$/, '').replace('.', '-'), list = EX_SUFFIX[ex].map((tail) => code + tail); return yahoo(list[0], list.slice(1)); }
        if (!ex && /^\d{6}$/.test(raw)) return yahoo(raw + '.KS', [raw + '.KQ']);
        return yahoo(raw);  // 그 밖에는 Yahoo 종목으로 본다 (NVDA, ^GSPC, KRW=X, 7203.T). 없으면 liveChart가 이름으로 검색해 본다
    }
