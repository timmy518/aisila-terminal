    function createAtlasMap() {
        const box = regionOf(state.region)[2];  // 대한민국·일본 탭으로 열면 그 나라 전체가 보이게 시작한다
        map = new maplibregl.Map(Object.assign({ container: 'at-map', style: 'https://tiles.openfreemap.org/styles/dark', keyboard: false, maxPitch: 75, attributionControl: { compact: true } },
            box ? { bounds: box, fitBoundsOptions: { padding: fitPad() } } : { center: state.view.center, zoom: state.view.zoom }));
        map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'bottom-right');
        map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');
    }
