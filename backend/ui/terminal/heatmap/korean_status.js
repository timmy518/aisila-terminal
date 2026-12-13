    function paintMapMkt() {
        chips('pmap-mkt', [['us', '미국 S&P 500'], ['k200', '코스피 200'], ['q150', '코스닥 150']], mapMkt, setMapMkt);
        paintMapNote();
        $('pmap-ext').style.display = mapMkt === 'us' ? '' : 'none';  // 정규장/시간외 고르기는 미국만
    }
    function setMapMkt(v) {
        if (mapMkt !== 'us' && mapMkt !== v) krLeave = mapMkt;  // 떠나는 한국 지도 (서버가 바로 빼게)
        mapMkt = v; store.set('mapMkt', v); krRows = []; krBySym.clear(); krInfo = null; krAt = 0; krPending.clear(); krHeadsDirty = false;
        paintMapMkt(); $('pmap-live').textContent = ''; $('pmap-live').title = ''; renderPmap();
        if (v !== 'us') loadKrMap().catch((err) => console.warn(err));
    }
    function renderPmap() {  // 지도 페이지의 큰 지도를 고른 시장으로
        const box = $('pmap');
        if (mapMkt === 'us') { if (mapRows.length) renderMap(box, true); return; }
        if (krRows.length) { renderMap(box, true, krRows, true); return; }
        const i = krInfo || {};
        box.innerHTML = `<div class="empty">${i.building ? `업종 자료(토스 섹터)를 처음 받는 중입니다 — 1~2분 걸립니다${i.progress ? ' · ' + esc(i.progress) : ''}` : i.fetchErr || i.error ? '불러오지 못했습니다: ' + esc(i.fetchErr || i.error) : '불러오는 중...'}</div>`;
    }
