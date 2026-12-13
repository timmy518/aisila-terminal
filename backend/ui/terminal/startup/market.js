
    setTheme(store.get('theme', 'amber'));
    renderWatchBtn();
    toggleFold($('news'), newsOpen, renderNews); toggleFold($('nw-list'), nwOpen, renderAllNews);
    $('btn-names').onclick = () => setNameLang(nameLang === 'ko' ? 'en' : 'ko');
    $('btn-names').textContent = nameLang === 'ko' ? '종목명 한' : '종목명 EN';
    showPage(Math.max(0, PAGES.findIndex((p) => '#' + p.id === location.hash)));
    tick(); setInterval(tick, 1000);

    chips('mk-tf', [['5m', '5분'], ['1d', '일'], ['1wk', '주']], marketTf, (v) => { marketTf = v; store.set('marketTf', v); loadQuotes().catch(console.warn); });
    setSectorTf(sectorTf);
    paintMapExt();
    paintMapMkt();
    $('heat').addEventListener('click', () => { if (mapRows.length) toggleMap(true); });
    $('map-close').onclick = () => toggleMap(false);
    ['heat', 'map-big', 'pmap'].forEach((id) => {
        $(id).addEventListener('mousemove', showMapTip);
        $(id).addEventListener('mouseleave', () => { $('map-tip').hidden = true; });
    });
    new ResizeObserver(() => { if (!$('map-overlay').hidden) renderMap($('map-big'), true); }).observe($('map-big'));
    new ResizeObserver(() => { if (onPage('map')) renderPmap(); }).observe($('pmap'));

    chips('tape-mode', [['auto', '자동'], ['stock', '미국'], ['kr', '국내'], ['crypto', '크립토']], tapeMode, (v) => { tapeMode = v; store.set('tapeMode', v); krSeedAt = 0; updateTapeHead(); });  // 국내(10-28)
    updateTapeHead();
