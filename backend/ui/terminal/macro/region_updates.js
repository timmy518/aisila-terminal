
    // 한국·일본·중국·유럽 화면은 장중에 바뀌는 칸(시장, 자산 성적, 한국의 수급·업종, 일본의 업종)만 따로 자주 받는다: 장중에는 3초마다 묻고, 장이 닫혀 있으면 1분마다.
    // 서버가 한국은 네이버, 나머지는 구글 파이낸스에서 받아 준다 (서버 쪽에서 한국 3초·그 밖 5초씩 붙잡아 둔다)
    const LIVE_REGIONS = ['kr', 'jp', 'cn', 'eu'];
    const regionLive = {};  // 지역 -> { panels, open, at }
    const regionShown = {};  // 칸 이름표 -> 지금 화면에 그려 둔 HTML (달라진 칸만 다시 그리려고)
    const regionMerged = (p) => { const live = regionLive[macroRegion]; return live && live.panels[p.id] ? { ...p, ...live.panels[p.id] } : p; };

    function renderRegion() {
        const data = regionData[macroRegion], other = macroRegion !== 'us';
        $('page-macro').classList.toggle('region', other);
        $('macro-note').textContent = other && data ? data.note : '';
        if (!other && $('macro-note-asof')) $('macro-note-asof').remove();
        if (!other || !data) return;
        $('macro-region').innerHTML = data.panels.map((p) => regionShown[p.id] = regionPanel(regionMerged(p))).join('');
    }

    async function loadRegionLive() {
        const region = macroRegion, last = regionLive[region] || { panels: {}, open: false, at: 0 };
        if (!LIVE_REGIONS.includes(region) || !regionData[region] || (!last.open && Date.now() - last.at < 60000)) return;
        regionLive[region] = { ...last, at: Date.now() };
        const data = await getJSON(`/api/mkt/region/${region}/live`);
        regionLive[region] = { panels: data.panels, open: data.open, at: Date.now() };
        if (macroRegion !== region) return;
        regionData[region].panels.forEach((p) => {
            if (!data.panels[p.id]) return;
            const html = regionPanel(regionMerged(p)), node = $('macro-region').querySelector(`.panel[data-id="${p.id}"]`);
            if (node && regionShown[p.id] !== html) { regionShown[p.id] = html; node.outerHTML = html; }
        });
    }

    async function loadRegion() {
        const region = macroRegion;
        if (region === 'us') return;
        if (!regionData[region]) $('macro-region').innerHTML = '<div class="empty" style="grid-column:1/-1">불러오는 중... (처음에는 10초쯤 걸립니다)</div>';
        try { regionData[region] = await getJSON('/api/mkt/region/' + region); asOf('macro-note', regionData[region].ts); }
        catch (err) { if (!regionData[region] && macroRegion === region) $('macro-region').innerHTML = '<div class="empty" style="grid-column:1/-1">이 지역의 자료를 불러오지 못했습니다</div>'; throw err; }
        if (macroRegion === region) renderRegion();
    }


