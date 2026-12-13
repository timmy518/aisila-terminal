// 관제 탭의 화면: 지도(가운데) · 레이어 목록(왼쪽) · 상세/사건/화제/생방송(오른쪽).
// 레이어가 무엇이고 어떻게 그리는지는 서버의 atlas_layers.json에 있고, 여기는 그 목록을 읽어 그린다. terminal.html의 $, esc, getJSON, placeTip, onPage를 같이 쓴다.
// 지도는 MapLibre(공개 라이브러리), 위성 위치 계산은 satellite.js, GPS 교란 칸은 h3-js, 영상은 hls.js를 필요할 때 불러온다.
const Atlas = (() => {
    'use strict';
/* @include atlas/config.js */
/* @include atlas/regions.js */
/* @include atlas/state.js */
/* @include atlas/start.js */
/* @include atlas/layout.js */
/* @include atlas/region_controls.js */
/* @include atlas/quake.js */
/* @include atlas/weather_library.js */
/* @include atlas/traffic.js */
/* @include atlas/region_switch.js */
/* @include atlas/icons.js */
/* @include atlas/base.js */
/* @include atlas/weather.js */
/* @include atlas/globe.js */
/* @include atlas/symbols.js */
/* @include atlas/render.js */
/* @include atlas/data.js */
/* @include atlas/movement.js */
/* @include atlas/updates.js */
/* @include atlas/switches.js */
/* @include atlas/overlays.js */
/* @include atlas/satellites.js */
/* @include atlas/categories.js */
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
/* @include atlas/flights.js */
/* @include atlas/history.js */
/* @include atlas/profile.js */
/* @include atlas/country.js */
/* @include atlas/news.js */
    async function renderBuzz(box) {
        box.innerHTML = '<div class="dim" style="padding:8px">받는 중...</div>';
        try {
            const d = await getJSON(API + 'live/social'); if (tab !== 'buzz') return;
            const tags = (list) => `<div class="at-tags">${list.map((t) => `<a href="${esc(t.link || '#')}" target="_blank" rel="noopener">${esc(t.term)}</a>`).join('') || '<span class="dim">없음</span>'}</div>`;
            box.innerHTML = `<h4>Bluesky에서 뜨는 주제</h4>${tags(d.bluesky)}<h4>Mastodon에서 뜨는 태그</h4>${tags(d.mastodon)}<div class="dim" style="padding:8px">나라별 화제는 왼쪽에서 "나라별 인기 검색어"를 켜고 지도 위의 낱말을 누르면 그 나라의 검색어·위키·뉴스가 함께 나옵니다. X(트위터)는 유료 통로뿐이라 넣지 않았습니다.</div>`;
        } catch (e) { box.innerHTML = '<div class="empty">화제를 받지 못했습니다</div>'; }
    }
    function renderTv(box) {
        const now = renderTv.now || conf.streams[0].channel;
        box.innerHTML = `<div class="at-tags">${conf.streams.map((s) => `<a href="#" data-channel="${esc(s.channel)}" class="${s.channel === now ? 'on' : ''}">${esc(s.name)}</a>`).join('')}</div>`
            + `<iframe class="at-tv" src="https://www.youtube-nocookie.com/embed/live_stream?channel=${encodeURIComponent(now)}&autoplay=1&mute=1" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe><div class="dim" style="padding:8px">방송사의 유튜브 생방송입니다. 방송이 없는 시간에는 "동영상을 볼 수 없음"으로 나옵니다.</div>`;
        box.querySelectorAll('[data-channel]').forEach((a) => a.addEventListener('click', (ev) => ev.preventDefault()));
    }
    return { start, shown, tick, force: false, debug: () => ({ map, conf, state, live, picked, sets }), turn: (id, on) => turn(layer(id), on), pick, openCountry, search, region: setRegion,
        // 지진 알림(atlas_alert.js)을 누르면: 그 지역 탭으로 바꾸고 그 자리로 (2026-10-27)
        focus: (region, lon, lat, zoom) => { if (!booted) return false; if (region && regionOf(state.region)[0] !== region) setRegion(region); if (lon != null && lat != null) setTimeout(() => { try { map.flyTo({ center: [lon, lat], zoom: zoom || 7, duration: 1200, essential: true }); } catch (e) { /* 지도가 바뀌는 중 */ } }, 400); return true; } };
})();
