// 관제 탭의 화면: 지도(가운데) · 레이어 목록(왼쪽) · 상세/사건/화제/생방송(오른쪽).
// 레이어가 무엇이고 어떻게 그리는지는 서버의 atlas_layers.json에 있고, 여기는 그 목록을 읽어 그린다. terminal.html의 $, esc, getJSON, placeTip, onPage를 같이 쓴다.
// 지도는 MapLibre(공개 라이브러리), 위성 위치 계산은 satellite.js, GPS 교란 칸은 h3-js, 영상은 hls.js를 필요할 때 불러온다.
const Atlas = (() => {
    'use strict';
/* @include atlas/config.js */
/* @include atlas/regions.js */
/* @include atlas/state.js */
/* @include atlas/start.js */
/* @include atlas/setup/map.js */
/* @include atlas/setup/base.js */
/* @include atlas/setup/overlays.js */
/* @include atlas/setup/restore.js */
/* @include atlas/setup/events.js */
/* @include atlas/setup/navigation.js */
/* @include atlas/setup/weather.js */
/* @include atlas/setup/search.js */
/* @include atlas/setup/tour.js */
/* @include atlas/layout.js */
/* @include atlas/region_controls.js */
/* @include atlas/quake.js */
/* @include atlas/weather_library.js */
/* @include atlas/traffic.js */
/* @include atlas/region_switch.js */
/* @include atlas/badges.js */
/* @include atlas/icons.js */
/* @include atlas/base.js */
/* @include atlas/weather.js */
/* @include atlas/globe.js */
/* @include atlas/symbols.js */
/* @include atlas/render.js */
/* @include atlas/request.js */
/* @include atlas/data.js */
/* @include atlas/movement.js */
/* @include atlas/updates.js */
/* @include atlas/switches.js */
/* @include atlas/overlays.js */
/* @include atlas/satellites.js */
/* @include atlas/category_list.js */
/* @include atlas/categories.js */
/* @include atlas/key_form.js */
/* @include atlas/credentials.js */
/* @include atlas/pointer.js */
/* @include atlas/selection.js */
/* @include atlas/zones.js */
/* @include atlas/search.js */
/* @include atlas/sidebar.js */
/* @include atlas/incidents.js */
/* @include atlas/tour.js */
/* @include atlas/actions.js */
/* @include atlas/cameras.js */
/* @include atlas/airports.js */
/* @include atlas/flights.js */
/* @include atlas/history.js */
/* @include atlas/profile.js */
/* @include atlas/country.js */
/* @include atlas/news.js */
/* @include atlas/media.js */
    return { start, shown, tick, publicHazards, force: false, debug: () => ({ map, conf, state, live, picked, sets }), turn: (id, on) => turn(layer(id), on), pick, openCountry, search, region: setRegion,
        // 지진 알림(atlas_alert.js)을 누르면: 그 지역 탭으로 바꾸고 그 자리로 (2026-10-27)
        focus: (region, lon, lat, zoom) => { if (!booted) return false; if (region && regionOf(state.region)[0] !== region) setRegion(region); if (lon != null && lat != null) setTimeout(() => { try { map.flyTo({ center: [lon, lat], zoom: zoom || 7, duration: 1200, essential: true }); } catch (e) { /* 지도가 바뀌는 중 */ } }, 400); return true; } };
})();
