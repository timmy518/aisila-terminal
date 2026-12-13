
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
    function optionTimeLeft(data, now) {
        // 만기일의 미국 동부 시각으로 환산한다. 캐시를 다시 읽을 때도 남은 시간을 갱신한다.
        data.expiries.forEach((e) => {
            const close = eastern(e.date, '16:00').getTime();
            e.dte = Math.max(0, (close - now) / 86400000);
        });
        return data;
    }

    const pendingChain = new Map();
    async function loadOptions(sym) {
        const hit = optCache[sym];
        if (hit && Date.now() - hit.at < 60000) return optionTimeLeft(hit.data, Date.now());
        if (pendingChain.has(sym)) return pendingChain.get(sym);
        const request = readOptionChain(sym);
        pendingChain.set(sym, request);
        try {
            return await request;
        } finally {
            pendingChain.delete(sym);
        }
    }

    async function readOptionChain(sym) {
        const data = await optFetch(sym);
        const now = Date.now();
        data.expiries.forEach((e) => {
            e.strikes = [...new Set(e.calls.concat(e.puts).map((r) => r[0]))].sort((a, b) => a - b);
            e.call = new Map(e.calls.map((r) => [r[0], r])); e.put = new Map(e.puts.map((r) => [r[0], r]));
        });
        optCache[sym] = { data, at: now };
        return optionTimeLeft(data, now);
    }
