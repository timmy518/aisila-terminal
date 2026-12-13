    function build() {
        createAtlasMap();
        map.on('load', () => {
            initAtlasBase();
            initAtlasOverlays();
            booted = true; drawZones();
            applyRegion(false, true); setRelief(state.relief);
            restoreAtlasLayers();
        });
        bindAtlasMapEvents();
        bindAtlasNavigation();
        bindAtlasWeather();
        bindAtlasSearch();
        setInterval(() => tick(false), 1000);
        bindAtlasTour();
        renderLayers(); renderSide();
    }
