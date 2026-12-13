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
