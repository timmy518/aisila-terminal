
    // ---------------------------------------------------------------- 지도
    const OURS = ['jq-quakes'];
    function layers() {
        if (!map || !attached || !ready()) return;
        try {
            if (!map.getSource('jq-quakes')) map.addSource('jq-quakes', { type: 'geojson', data: EMPTY });
//             if (!map.getSource('jq-eew')) map.addSource('jq-eew', { type: 'geojson', data: EMPTY });
//             if (!map.getSource('jq-pts')) map.addSource('jq-pts', { type: 'geojson', data: EMPTY });
            if (!map.getLayer('jq-quakes')) map.addLayer({ id: 'jq-quakes', type: 'circle', source: 'jq-quakes', paint: {
                'circle-radius': ['interpolate', ['linear'], ['get', 'mag'], 0, 3, 3, 5, 5, 10, 7, 18, 9, 28], 'circle-color': ['get', 'color'],
                'circle-opacity': ['interpolate', ['linear'], ['get', 'hours'], 0, 0.9, 24, 0.6, 168, 0.3],
                'circle-stroke-color': ['case', ['<', ['get', 'hours'], 1], '#ffffff', '#000000'], 'circle-stroke-width': ['case', ['<', ['get', 'hours'], 1], 2, 0.7] } });
//             if (!map.getLayer('jq-eew-s')) map.addLayer({ id: 'jq-eew-s', type: 'fill', source: 'jq-eew', filter: ['==', ['get', 'kind'], 'S'], paint: { 'fill-color': '#ff3b30', 'fill-opacity': 0.1 } });
//             if (!map.getLayer('jq-eew-line')) map.addLayer({ id: 'jq-eew-line', type: 'line', source: 'jq-eew', filter: ['in', ['get', 'kind'], ['literal', ['P', 'S']]], paint: { 'line-color': ['match', ['get', 'kind'], 'P', '#4da3ff', '#ff3b30'], 'line-width': 2 } });
//             if (!map.getLayer('jq-eew-epi')) map.addLayer({ id: 'jq-eew-epi', type: 'circle', source: 'jq-eew', filter: ['==', ['get', 'kind'], 'epi'], paint: { 'circle-radius': 8, 'circle-color': 'rgba(0,0,0,0)', 'circle-stroke-color': '#ff3b30', 'circle-stroke-width': 3 } });
//             if (!map.getLayer('jq-pts')) map.addLayer({ id: 'jq-pts', type: 'circle', source: 'jq-pts', paint: {
//                 'circle-radius': 2.4, 'circle-color': ['get', 'color'], 'circle-stroke-color': '#000000', 'circle-stroke-width': 0.5 } });
//             // 관측점마다 진도 계급을 색 네모 + 숫자로 (2026-10-27 사용자: "색깔이나 동그라미가 아닌 색깔과 숫자로 더 직관적으로")
//             // 그림은 atlas.js 의 badgeImage 가 그린다('bdg|글자|색|w', w = 오르는 중 흰 테두리). 겹치면 센 곳부터, 가려진 곳은 위의 작은 점만
//             if (!map.getLayer('jq-pts-n')) map.addLayer({ id: 'jq-pts-n', type: 'symbol', source: 'jq-pts', filter: ['!=', ['get', 't'], '0'], layout: {  // 진도 0(오르기만 하는 곳)은 점만
//                 'icon-image': ['concat', 'bdg|', ['get', 't'], '|', ['get', 'color'], ['case', ['==', ['get', 'r'], 1], '|w', '']],
//                 'icon-size': ['interpolate', ['linear'], ['zoom'], 3, 0.75, 7, 1, 11, 1.2], 'icon-allow-overlap': false, 'icon-padding': 1, 'symbol-sort-key': ['-', 0, ['get', 'v']] } });
            lift();
        } catch (e) { /* 지도 꾸밈을 바꾸는 중이면 다음 styledata에 다시 */ }
    }
