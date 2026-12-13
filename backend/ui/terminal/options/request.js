
    // ---- 옵션 체인 (서버가 준 줄: [행사가, 매수호가, 매도호가, 최근가, 거래량, 미결제, IV, 델타, 감마, 세타, 베가])
    // 출처 (12-08): CBOE 가 막혀 서버가 MarketData.app → Alpaca → Tradytics 를 차례로 부르고, 빈 칸은 OCC 미결제약정·블랙-숄즈로 채운다 (market.load_stock_options).
    // 응답에 source(출처) · session(가격의 거래일, 장중이면 오늘) · live · next(다음 자료가 나오는 유닉스 초) · note · fill(채운 수) · partial(빠진 것) · tried(거쳐 온 출처)가 더 온다
    const optCache = {};  // 종목 -> { data, at }
    async function optFetch(sym) {  // 못 받으면 서버가 붙인 까닭(출처마다 열쇠 없음·한도 등)을 그대로 올린다
        const res = await fetch(`/api/mkt/stock/${encodeURIComponent(sym)}/options`, { cache: 'no-store' });
        if (res.status === 401) { location.href = '/login'; throw new Error('로그인이 풀렸습니다'); }
        const data = await res.json().catch(() => null);
        if (!res.ok || !data || !Array.isArray(data.expiries)) throw new Error(String((data && data.detail) || `HTTP ${res.status}`));
        return data;
    }
    async function loadOptions(sym) {
        const hit = optCache[sym];
        if (hit && Date.now() - hit.at < 60000) return hit.data;
        const data = await optFetch(sym);
        const now = Date.now();
        data.expiries.forEach((e) => {
            e.dte = Math.max(0, (Date.parse(e.date + 'T20:00:00Z') - now) / 86400000);  // 만기일 장 마감(미 동부 16시)까지 남은 날
            e.strikes = [...new Set(e.calls.concat(e.puts).map((r) => r[0]))].sort((a, b) => a - b);
            e.call = new Map(e.calls.map((r) => [r[0], r])); e.put = new Map(e.puts.map((r) => [r[0], r]));
        });
        optCache[sym] = { data, at: now };
        return data;
    }
