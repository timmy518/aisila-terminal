
    // 지표 고르기 (차트 탭 위쪽): 켜고 끄면 떠 있는 실시간 차트 모두에 바로 적용된다
    function renderInds() {
        $('ch-inds').innerHTML = IND_MAIN.concat(IND_SUB).map((name) => `<button type="button" class="chip${chartInds.includes(name) ? ' on' : ''}" data-ind="${name}" title="${IND_NAME[name] || name}${IND_MAIN.includes(name) ? ' (봉 위에 겹침)' : ' (아래 칸)'}">${name}</button>`).join('');
    }
    function toggleInd(name) {
        chartInds = chartInds.includes(name) ? chartInds.filter((n) => n !== name) : chartInds.concat(name);
        store.set('chartInds', JSON.stringify(chartInds));
        liveCharts.forEach((c) => { if (!c.fixed) c.setInds(chartInds); });
        renderInds();
    }
