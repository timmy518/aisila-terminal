    async function loadMap() {
        let rows = [];
        let at = 0;
        try { const data = await getJSON('/api/mkt/map'); rows = data.rows; at = (data.ts || 0) * 1000; } catch (err) { console.warn(err); }
        rows.forEach((r) => {  // 서버 자료보다 새로 받은 가격이 있으면 그것으로 (시간외는 '시간외 포함'일 때만, 정규장 것보다 나중이면)
            const t = mapTick.get(r.sym), e = mapExt ? mapTickExt.get(r.sym) : null;
            if (t && t.at > at) mapApply(r, t.price, false);
            if (e && e.at > at && (!t || e.at > t.at)) mapApply(r, e.price, true);
        });
        if (rows.length) {
            mapRows = rows;
            mapBySym.clear();
            rows.forEach((r) => mapBySym.set(r.sym, r));
        } else if (!mapRows.length) {
            sectors = (await getJSON('/api/mkt/sectors')).rows;  // 종목 지도를 못 받으면 섹터 ETF 11칸으로 대신한다
        }
        renderHeat();
    }
