// 관제 탭의 화면: 지도(가운데) · 레이어 목록(왼쪽) · 상세/사건/화제/생방송(오른쪽).
// 레이어가 무엇이고 어떻게 그리는지는 서버의 atlas_layers.json에 있고, 여기는 그 목록을 읽어 그린다. terminal.html의 $, esc, getJSON, placeTip, onPage를 같이 쓴다.
// 지도는 MapLibre(공개 라이브러리), 위성 위치 계산은 satellite.js, GPS 교란 칸은 h3-js, 영상은 hls.js를 필요할 때 불러온다.
const Atlas = (() => {
    'use strict';
    const API = '/api/mkt/atlas/';
    const LIB = { map: 'https://unpkg.com/maplibre-gl@5.24.0/dist/maplibre-gl', sat: 'https://unpkg.com/satellite.js@5.0.0/dist/satellite.min.js', h3: 'https://unpkg.com/h3-js@4.5.0/dist/h3-js.umd.js', hls: 'https://unpkg.com/hls.js@1.7.3/dist/hls.min.js' };
    const EMPTY = { type: 'FeatureCollection', features: [] }, FONT = ['Noto Sans Regular'], TABS = [['detail', '상세'], ['feed', '사건'], ['buzz', '화제'], ['tv', '생방송']];
    const KEY_HELP = { vworld_key: 'vworld.kr', aisstream_key: 'aisstream.io', opensky_client_id: 'opensky-network.org', opensky_client_secret: 'opensky-network.org', its_kr_key: 'its.go.kr', windy_webcams_key: 'api.windy.com', ucdp_token: 'ucdp.uu.se', kma_key: 'apihub.kma.go.kr', seoul_key: 'data.seoul.go.kr', ioc_slsmf_key: 'ioc-sealevelmonitoring.org (가입 → 계정에서 gauges_API 그룹 요청 → API 페이지에서 열쇠)' };
    // 지도 탭 (2026-10-12): [이름표, 이름, 들어올 때 맞출 범위(서남·동북 모서리), 설명, 지도를 묶어 둘 범위, 가장 멀리 볼 수 있는 배율]. 전세계는 범위 없이 마지막으로 보던 자리(state.view)로 돌아간다.
    // 대한민국·일본 탭은 전세계 지도를 쓰지 않고 그 나라만의 지도를 따로 받아 쓴다 (서버 목록의 regions[탭].bases: 한국은 브이월드, 일본은 국토지리원). 그 탭에서는 전세계 지도(벡터)를 숨기고 지도를 그 나라 둘레에 묶는다.
    // 묶는 범위는 맞출 범위보다 넉넉하다 (가로로 아주 긴 화면에서도 나라 전체를 한눈에 볼 수 있게). 배율 하한은 그 나라 지도가 가진 가장 작은 단계에 맞춘 것 (타일 단계 = 지도 배율 + 1)
    // 켠 레이어는 탭마다 따로 기억한다: state.on은 지금 탭의 것, 다른 탭의 것은 state.sel[탭]. 레이어에 tabs: ['world', 'kr']처럼 적으면 그 탭들의 목록에만 나온다
    const REGIONS = [['world', '전세계', null, '', null, 0],
        ['kr', '대한민국', [[124.4, 32.9], [132.0, 38.9]], '대한민국 지도 (브이월드)', [[117.0, 28.0], [139.5, 43.5]], 5],
        ['jp', '일본', [[122.5, 24.0], [146.5, 46.0]], '일본 지도 (국토지리원)', [[100.0, 12.0], [169.0, 56.0]], 4]];
    const fitPad = () => (el('at-map').clientWidth < 520 ? { top: 40, bottom: 26, left: 6, right: 6 } : { top: 44, bottom: 30, left: 24, right: 24 });  // 위쪽의 찾기 칸·도구 줄에 가리지 않게
    let worldLayers = [];  // 전세계 지도(벡터 스타일)의 층들과 원래 보임 상태: 나라 탭에서는 숨긴다
    // 그 탭이 쓸 바탕 지도 목록. 나라 탭에서 쓸 수 있는 것이 없으면(열쇠가 없으면) null → 전세계 지도를 임시로 쓴다
    const ownBases = (id) => { const r = conf && conf.regions && conf.regions[id]; const list = r && r.bases ? r.bases.filter((b) => !b.need || conf.keys[b.need]) : []; return list.length ? list : null; };
    const baseList = () => ownBases(state.region) || conf.bases;
    // 그 탭에 들어올 때 켤 레이어를 정해 두었으면 그 목록 (서버 목록의 regions[탭].on). 정해 둔 탭은 고를 때마다 그 레이어만 켠다. 없으면 null → 그 탭에서 마지막으로 켜 둔 것을 기억한다
    const presetOf = (id) => { const r = conf && conf.regions && conf.regions[id]; return r && Array.isArray(r.on) ? r.on : null; };
    const presetOn = (list) => Object.fromEntries(conf.layers.map((l) => [l.id, list.includes(l.id)]));
    const regionOf = (id) => REGIONS.find((r) => r[0] === id) || REGIONS[0];
    const allowed = (l, region) => !l.tabs || l.tabs.includes(region || state.region);
    let map = null, conf = null, state = null, tab = 'detail', picked = null, hls = null, booted = false, moveTimer = 0, tipAt = 0;  // navOnly: 네비 전용 화면(/nav)으로 열렸다 (2026-10-18)
    const live = {}, sets = {}, loaded = {};  // 레이어별 상태 { rows, cols, at, busy, note, count } · 한 번만 받는 자료 · 불러온 라이브러리
    const el = (id) => document.getElementById(id), layer = (id) => conf.layers.find((l) => l.id === id);
    const save = () => { try { localStorage.setItem('atlasState', JSON.stringify(state)); } catch (e) { /* 저장 공간을 못 쓰는 환경 */ } };  // 네비 전용 화면은 관제 탭의 설정과 따로
    const script = (url) => (loaded[url] = loaded[url] || new Promise((done, fail) => { const n = document.createElement('script'); n.src = url; n.onload = done; n.onerror = () => { delete loaded[url]; fail(new Error('라이브러리를 받지 못함')); }; document.head.appendChild(n); }));
    const ago = (ts) => { const s = Date.now() / 1000 - ts, a = Math.abs(s), t = a < 90 ? `${Math.round(a)}초` : a < 5400 ? `${Math.round(a / 60)}분` : a < 129600 ? `${Math.round(a / 3600)}시간` : `${Math.round(a / 86400)}일`; return s >= 0 ? `${t} 전` : `${t} 뒤`; };
    const when = (ts) => (ts ? `${new Date(ts * 1000).toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })} (${ago(ts)})` : '–');
    const fmt = (v, unit) => (unit === 'time' ? when(Number(v)) : v === '' || v == null ? '–' : `${typeof v === 'number' ? v.toLocaleString('en-US') : v}${unit ? ' ' + unit : ''}`);

    // ---------------------------------------------------------------- 틀
    function start(root) {
        try { state = JSON.parse(localStorage.getItem('atlasState') || 'null'); } catch (e) { state = null; }
        state = Object.assign({ on: null, base: 'dark', globe: false, relief: false, view: { center: [127.8, 36.2], zoom: 6 }, zones: [], alerts: [], tour: false, region: 'world', sel: {}, baseOf: {} }, state || {});
        state.baseOf = state.baseOf || {};
        state.region = regionOf(state.region)[0]; state.sel = state.sel || {};
        root.innerHTML = `<div class="at-regions"><span id="at-regions" title="지도 탭: 전세계는 마지막으로 보던 자리로, 대한민국·일본은 그 나라 전체가 보이게 엽니다. 켠 레이어는 탭마다 따로 기억합니다"></span><span class="sub" id="at-region-note"></span><div class="at-cats" id="at-cats" title="레이어 분류: 고른 분류의 레이어만 왼쪽 목록에 보인다 (켠 레이어는 그대로 지도에 남는다). 지도 탭마다 따로 기억한다"></div></div>`
            + `<div class="panel"><div class="panel-title">레이어 <span class="sub" id="at-count"></span></div><div class="panel-body" id="at-layers"><div class="empty">불러오는 중...</div></div><div id="at-keys"></div></div>`
            + `<div class="at-main"><div id="at-map"></div><div class="at-top"><input type="text" id="at-q" placeholder="곳·편명·선박·인물 찾기 (Enter)" autocomplete="off"><div id="at-found" hidden></div></div>`
            + `<div class="at-tools"><span id="at-bases"></span><button type="button" class="chip" id="at-globe" title="둥근 지구로 보기">지구본</button><button type="button" class="chip" id="at-relief" title="땅의 높낮이를 입체로 (기울여 보려면 Ctrl을 누른 채 끌기)">입체 지형</button><select id="at-wx" title="움직이는 기상 지도를 지금 지도 위에 겹친다 (Windy). 켜면 지도 배율이 정수 단계에 맞춰지고, 지도를 옮길 때마다 다시 그린다"></select><button type="button" class="chip" id="at-ns" title="바람·해류·파도가 흐르는 지구본 (earth.nullschool.net)을 이 자리에 띄운다">기상 지구본</button><button type="button" class="chip" id="at-boats" title="선박 추적 사이트가 내놓은 끼워 넣기 지도를 이 자리에 띄운다. 한국 근해처럼 우리 수신이 비는 곳의 배를 볼 수 있고, 그 지도 안에서 배를 누를 수 있다">선박 지도</button><button type="button" class="chip" id="at-tour" title="켜 두면 한국 도로의 교통사고를 새것부터 차례로 30초씩 보여 준다: 그 지점으로 가서 가장 가까운 CCTV를 틀어 준다. 새 사고가 들어오면 차례를 기다리지 않고 바로 그 사고로 간다. 지도를 직접 만지면 1분 동안 멈췄다가 이어 간다">사고 자동 순회</button><button type="button" class="chip" id="at-kma" hidden title="기상청 API허브의 API 658건(관측·예보·특보·레이더·위성·수치모델·항공·해양·세계기상 …)을 분류에서 골라 인자를 채워 불러 본다. 표·그림·파일로 보여 준다. 부른 만큼 하루 한도(20,000건·5GB)에서 나간다">기상청 자료실</button><button type="button" class="chip" id="at-quake" hidden title="일본 기상청 지진·쓰나미 발표와 관측 정보를 봅니다">지진·쓰나미</button></div><iframe id="at-wx-frame" hidden></iframe><div id="at-ns-box" hidden><div class="at-ns-bar" id="at-ns-bar"></div><iframe id="at-ns-frame"></iframe></div><div id="at-kma-box" hidden></div>`
            + `<div class="at-foot"><span id="at-clock"></span><span id="at-pos"></span><span id="at-msg"></span></div></div>`
            + `<div class="panel"><div class="panel-title"><span id="at-side-title">상세</span><span class="right" id="at-tabs"></span></div><div class="panel-body" id="at-side"></div></div>`;
        const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = LIB.map + '.css'; document.head.appendChild(css);
        Promise.all([script(LIB.map + '.js'), getJSON(API + 'layers')]).then(([, body]) => { conf = body; if (!state.on) state.on = Object.fromEntries(conf.layers.filter((l) => l.on).map((l) => [l.id, true])); if (presetOf(state.region)) state.on = presetOn(presetOf(state.region)); conf.layers.forEach((l) => { if (!allowed(l)) state.on[l.id] = false; else if (l.on && !(l.id in state.on)) state.on[l.id] = true; }); build(); })
            .catch((err) => { el('at-layers').innerHTML = `<div class="empty">지도를 불러오지 못했습니다.<br>${esc(err.message || '')}<br>서버(컨테이너)를 다시 켰는지, 인터넷이 되는지 확인해 주세요.</div>`; });
    }
    function build() {
        const box = regionOf(state.region)[2];  // 대한민국·일본 탭으로 열면 그 나라 전체가 보이게 시작한다
        map = new maplibregl.Map(Object.assign({ container: 'at-map', style: 'https://tiles.openfreemap.org/styles/dark', keyboard: false, maxPitch: 75, attributionControl: { compact: true } },
            box ? { bounds: box, fitBoundsOptions: { padding: fitPad() } } : { center: state.view.center, zoom: state.view.zoom }));
        map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'bottom-right');
        map.addControl(new maplibregl.ScaleControl({ unit: 'metric' }), 'bottom-left');
        map.on('load', () => {
            worldLayers = map.getStyle().layers.map((l) => ({ id: l.id, vis: (l.layout && l.layout.visibility) || 'visible' }));
            ['z-base', 'z-raster', 'z-fill', 'z-line'].forEach((id) => map.addLayer({ id, type: 'background', paint: { 'background-opacity': 0 } }));  // 겹치는 차례를 지키는 자리표: 바탕 그림 < 겹침 그림 < 면 < 선 < 점
            map.getStyle().layers.filter((l) => l.type === 'symbol').forEach((l) => {  // 지명은 바탕 그림(위성 사진 등) 위에 보이게 올리고, 한글 이름이 있으면 한글로
                map.moveLayer(l.id, 'z-raster');
                if (l.layout && l.layout['text-field'] && JSON.stringify(l.layout['text-field']).includes('name')) map.setLayoutProperty(l.id, 'text-field', ['coalesce', ['get', 'name:ko'], ['get', 'name_ko'], ['get', 'name:latin'], ['get', 'name']]);
            });
            icons();
            map.addSource('at-pick', { type: 'geojson', data: EMPTY });
            map.addLayer({ id: 'at-trail', type: 'line', source: 'at-pick', filter: ['==', ['geometry-type'], 'LineString'], paint: { 'line-color': '#ffffff', 'line-width': 1.5, 'line-opacity': 0.7, 'line-dasharray': [2, 2] } });
            map.addLayer({ id: 'at-ring', type: 'circle', source: 'at-pick', filter: ['==', ['geometry-type'], 'Point'], paint: { 'circle-radius': 13, 'circle-color': 'rgba(0,0,0,0)', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 2 } });
            map.addSource('at-zones', { type: 'geojson', data: EMPTY });
            map.addLayer({ id: 'at-zones-fill', type: 'fill', source: 'at-zones', paint: { 'fill-color': '#ffb000', 'fill-opacity': 0.06 } }, 'z-fill');
            map.addLayer({ id: 'at-zones-line', type: 'line', source: 'at-zones', paint: { 'line-color': '#ffb000', 'line-width': 1.2, 'line-dasharray': [3, 2] } }, 'z-line');
            map.addLayer({ id: 'at-zones-name', type: 'symbol', source: 'at-zones', layout: { 'text-field': ['get', 'name'], 'text-font': FONT, 'text-size': 11, 'symbol-placement': 'line', 'text-offset': [0, -0.8] }, paint: { 'text-color': '#ffb000', 'text-halo-color': '#000', 'text-halo-width': 1.4 } });
            booted = true; drawZones();
            applyRegion(false, true); setRelief(state.relief);
            // 이전 버전에서 다른 화면을 열면서 잠시 꺼 둔 레이어만 복원한다.
            if (Array.isArray(state.nsHold)) {
                for (const id of state.nsHold) {
                    const l = layer(id);
                    if (l && allowed(l)) state.on[id] = true;
                }
            }
            delete state.nsHold;
            delete state.epiTab;
            for (const selected of [state.on, ...Object.values(state.sel)]) {
                if (selected) delete selected.outbreaks;
            }
            save();
            conf.layers.forEach((l) => { if (state.on[l.id]) turn(l, true); });
            renderLayers();
        });
        map.on('moveend', () => { const c = map.getCenter(); /* 보던 자리는 전세계 탭의 것만 기억한다 */ if (state.region === 'world') state.view = { center: [+c.lng.toFixed(3), +c.lat.toFixed(3)], zoom: +map.getZoom().toFixed(2) }; save(); clearTimeout(moveTimer); moveTimer = setTimeout(() => tick(true), 500); syncWeather(); });
        map.on('mousemove', hover); map.on('mouseout', () => { el('map-tip').hidden = true; });
        map.on('click', click); map.on('contextmenu', (ev) => spot(ev.lngLat));
        map.on('styleimagemissing', badgeImage);  // 'bdg|…' 표지 그림 (바탕 지도를 바꿔 그림이 지워져도 다시 그린다)
        map.on('error', (ev) => { const m = ev && ev.error && ev.error.message; if (m && !/tile|Failed to fetch|AJAXError|404/i.test(m)) console.warn('[관제]', m); });
        el('at-regions').innerHTML = REGIONS.map(([id, name]) => `<button type="button" class="chip" data-region="${id}">${name}</button>`).join('');
        el('at-regions').onclick = (ev) => { const r = ev.target.dataset.region; if (r) setRegion(r); };
        el('at-cats').onclick = (ev) => { const b = ev.target.closest('[data-cat]'); if (b) pickCat(b.dataset.cat); };
        el('at-keys').addEventListener('click', (ev) => { if (ev.target.closest('[data-keyput]')) { const f = el('at-keyform'); keyForm(!f || f.hidden); } });  // 열쇠 넣기 칸 (2026-10-27)
        paintRegion();
        el('at-tabs').innerHTML = TABS.map(([id, name]) => `<button type="button" class="chip${id === tab ? ' on' : ''}" data-tab="${id}">${name}</button>`).join('');
        el('at-tabs').onclick = (ev) => { const t = ev.target.dataset.tab; if (t) showTab(t); };
        el('at-bases').onclick = (ev) => { const b = ev.target.dataset.base; if (b) setBase(b); };
        el('at-globe').onclick = () => setGlobe(!state.globe); el('at-relief').onclick = () => setRelief(!state.relief);
        el('at-wx').innerHTML = WINDY.map(([id, name]) => `<option value="${id}">${name}</option>`).join(''); el('at-wx').onchange = (ev) => setWeather(ev.target.value);
        el('at-boats').onclick = () => globeView(true, 'boats:vf'); el('at-ns').onclick = () => globeView(true, NULLSCHOOL.some((n) => n[0] === globeView.path) ? globeView.path : NULLSCHOOL[0][0]); el('at-ns-bar').onclick = (ev) => { const v = ev.target.dataset.ns; if (v === 'close') globeView(false); else if (v) globeView(true, v); };
        map.on('movestart', () => { if (wxKind) el('at-wx-frame').style.opacity = 0; });
        el('at-layers').addEventListener('change', (ev) => { const l = layer(ev.target.dataset.id); if (l) turn(l, ev.target.checked); });
        el('at-q').addEventListener('keydown', (ev) => { if (ev.key === 'Enter') search(ev.target.value.trim()); if (ev.key === 'Escape') el('at-found').hidden = true; });
        el('at-found').onclick = (ev) => { const row = ev.target.closest('[data-i]'); if (row) go(search.hits[Number(row.dataset.i)]); };
        el('at-side').addEventListener('click', sideClick);
        setInterval(() => tick(false), 1000);
        el('at-tour').onclick = () => setTour(!state.tour); el('at-tour').classList.toggle('on', !!state.tour);
        el('at-kma').onclick = () => kmaLab(el('at-kma-box').hidden);
        el('at-quake').onclick = () => quakeView(!el('at-quake').classList.contains('on'));
        ['mousedown', 'touchstart', 'wheel'].forEach((name) => map.on(name, () => { tour.hold = Date.now() + 60000; }));  // 지도를 직접 만지면 순회를 1분 멈춘다 (순회가 지도를 옮기는 것은 이 사건들을 내지 않는다)
        setInterval(tourTick, 1000);
        renderLayers(); renderSide();
    }
    // ---------------------------------------------------------------- 지도 탭 바꾸기
    function paintRegion() {
        const r = regionOf(state.region);
        el('at-regions').querySelectorAll('.chip').forEach((b) => b.classList.toggle('on', b.dataset.region === r[0]));
        const need = r[0] !== 'world' && !ownBases(r[0]) && conf.regions && conf.regions[r[0]] ? (conf.regions[r[0]].bases.find((b) => b.need) || {}).need : '';
        el('at-region-note').textContent = !r[3] ? '' : need ? `${r[1]} 전용 지도는 열쇠(${need})를 넣으면 켜집니다 · 그때까지는 전세계 지도를 임시로 씁니다`
            : `${r[3]} · 이 나라 지도만 따로 받아 씁니다 · ` + (presetOf(r[0]) ? `이 탭을 누를 때마다 전체 보기와 정해 둔 레이어 ${presetOf(r[0]).length}개로 돌아옵니다` : '탭을 다시 누르면 전체 보기로 · 켠 레이어는 탭마다 따로 기억합니다');
        el('at-tour').hidden = r[0] === 'jp';  // 사고 자동 순회는 한국 도로의 것이다
        el('at-globe').hidden = r[0] !== 'world';  // 지구본은 전세계 탭에서만
        el('at-kma').hidden = r[0] !== 'kr' || !conf.keys.kma_key; if (r[0] !== 'kr') kmaLab(false);
        if (el('at-quake')) { el('at-quake').hidden = r[0] !== 'jp'; if (r[0] !== 'jp') quakeView(false); quakeWatch(r[0]); }  // 지진 실시간은 일본 탭에서만 · 일본 탭에 있는 동안은 창을 안 열어도 지켜보다 자동 확대 (2026-10-26)  // 기상청 자료실은 대한민국 탭에서만
        kmaUse(); itsUse();
    }
    // 기상청 자료실 (대한민국 탭): 기상청 API허브의 API 목록에서 골라 불러 보는 화면. 지도 자리에 덮어 띄운다. 처음 열 때 atlas_kma.js를 받는다
    // 일본 지진 실시간 (일본 탭, 2026-10-22): 기상청 지진·쓰나미 정보를 지도 오른쪽 위에 띄운다. 처음 열 때 atlas_quake.js를 받는다
    function quakeView(on) {
        const b = el('at-quake'); if (!b) return;
        b.classList.toggle('on', !!on);
        if (on) script(API + 'file/atlas_quake.js').then(() => { if (b.classList.contains('on')) AtlasQuake.open({ map, root: el('at-map').parentNode, close: () => quakeView(false), ready: () => booted, auto: quakeAuto }); })
            .catch(() => { b.classList.remove('on'); el('at-msg').textContent = '지진·쓰나미 화면을 받지 못했습니다. 잠시 뒤 다시 눌러 주세요'; });
        else if (typeof AtlasQuake !== 'undefined') AtlasQuake.close();
    }
    // 지진 자동 확대를 할지: 레이어 목록 '지진' 분류의 켜기·끄기 칸(jp_autozoom). 그 칸이 없는 레이어 파일이면 늘 한다
    const quakeAuto = () => { const l = conf && conf.layers.find((x) => x.id === 'jp_autozoom'); return !l || swOn(l); };
    // 일본 탭 지켜보기 (2026-10-26 사용자 "지진창을 안열어도 일본탭에선 자동으로"): 기상청 새 지진 정보가 나오면 그곳으로 자동 확대
    // 일본 탭: 지진·쓰나미 전부 지켜보기 · 대한민국 탭(2026-10-27): 일본 동해·대한해협 쪽 쓰나미 경보/주의보만 지켜보다 자동 확대·알림
    function quakeWatch(region) {
        const on = region === 'jp' || region === 'kr';
        if (on) script(API + 'file/atlas_quake.js').then(() => { const r = regionOf(state.region)[0]; if ((r === 'jp' || r === 'kr') && AtlasQuake.watch) AtlasQuake.watch(true, { map, root: el('at-map').parentNode, ready: () => booted, openWindow: () => quakeView(true), auto: quakeAuto, region: r }); }).catch(() => { /* 다음에 일본·대한민국 탭에 들어올 때 다시 */ });
        else if (typeof AtlasQuake !== 'undefined' && AtlasQuake.watch) AtlasQuake.watch(false);
    }
    function kmaLab(on) {
        const box = el('at-kma-box'); if (!box) return;
        box.hidden = !on; el('at-kma').classList.toggle('on', !!on);
        if (on) script(API + 'file/atlas_kma.js').then(() => AtlasKma.open(box, () => kmaLab(false), kmaUse)).catch(() => { box.innerHTML = '<div class="empty">자료실 화면을 받지 못했습니다. 잠시 뒤 다시 눌러 주세요.</div>'; });
    }
    // 기상청 하루 사용량 (서버가 센 것: 호출 수·받은 용량). 대한민국 탭의 레이어 목록 아래에 보인다. given: 방금 받은 사용량이 있으면 그것으로
    async function kmaUse(given) {
        if (!conf || state.region !== 'kr' || !conf.keys.kma_key) { kmaUse.text = ''; if (el('at-kma-use')) el('at-kma-use').textContent = ''; return; }
        kmaUse.at = Date.now();
        try {
            const u = given || await getJSON(API + 'kma/usage'), n = (v) => v.toLocaleString('en-US'), mb = u.bytes / 1048576;
            kmaUse.text = `기상청 오늘 ${n(u.calls)} / ${n(u.limit.calls)}건 · ${mb >= 100 ? Math.round(mb) : mb.toFixed(1)}MB / ${Math.round(u.limit.bytes / 1073741824)}GB` + (u.stopped ? ' · 한도 보호로 멈춤' : '');
            kmaUse.tip = `한국 시각 ${u.day} · ${n(u.stop.calls)}건 또는 ${(u.stop.bytes / 1073741824).toFixed(1)}GB에서 스스로 멈춥니다 · 자료실 ${n(u.lab_calls)}건\n` + Object.entries(u.by).map(([k, v]) => `${k} ${n(v[0])}건 ${(v[1] / 1048576).toFixed(1)}MB`).join(' · ') + (u.last_error ? `\n마지막 오류: ${u.last_error}` : '');
        } catch (e) { /* 다음 차례에 다시 */ }
        const box = el('at-kma-use'); if (box) { box.textContent = kmaUse.text || ''; box.title = kmaUse.tip || ''; }
    }
    // 국가교통정보센터 이달 쓴 양 (서버가 API별로 센 것 + 그쪽 인증키 화면에서 옮겨 적은 값). 대한민국 탭의 기상청 줄 밑에 보인다 — 2026-10-17
    async function itsUse() {
        if (!conf || state.region !== 'kr' || !conf.keys.its_kr_key) { itsUse.text = ''; if (el('at-its-use')) el('at-its-use').textContent = ''; return; }
        itsUse.at = Date.now();
        try {
            const u = await getJSON(API + 'its/usage'), n = (v) => Number(v || 0).toLocaleString('en-US'), list = Object.entries(u.api || {}), stop = u.stop_at || {};
            const short = { cctvInfo: 'CCTV', trafficInfo: '소통', eventInfo: '돌발', vmsInfo: 'VMS', vslInfo: 'VSL', disasterInfo: '재난', dangerousCarInfo: '위험물질', bypassFCastInfo: '예측' };
            const resting = u.resting_min || list.some(([, a]) => a.resting_min);
            itsUse.text = (list.length ? `교통정보센터 이달 ${list.map(([k, a]) => `${short[k] || a.name} ${n(a.used)}`).join(' · ')} / 각 ${n(u.limit)}건` : `교통정보센터 이달 ${n(u.calls)}건 / 각 ${n(u.limit)}건`) + (resting ? ' · 한도 초과로 쉬는 중' : '');
            itsUse.tip = `${u.month} · API마다 한도 ${n(u.limit)}건 · 영상 모으기는 ${n(stop.cctv)}건, 지도·길 찾기는 ${n(stop.map)}건에서 스스로 멈춥니다\n`
                + list.map(([, a]) => `${a.name} ${n(a.used)}건 (이 서버가 센 것 ${n(a.counted)})${a.resting_min ? ` · ${a.resting_min}분 쉬는 중` : ''}`).join('\n')
                + (u.seed_at ? `\n${u.seed_at}에 교통정보센터 화면의 숫자로 맞추고 그 뒤로 센 것을 더함` : '\n이 서버가 켜진 뒤부터 센 것 (그 전 몫은 settings.json의 its_month_seed로 맞춘다)')
                + `\n쓰는 곳: ${Object.entries(u.by || {}).map(([k, v]) => `${k} ${n(v)}`).join(' · ') || '없음'}`
                + (u.forecast ? (u.forecast.sections ? `\n교통예측 구간 ${u.forecast.sections}개 · 링크 ${n(u.forecast.links)}개 (${u.forecast.built})` : u.forecast.busy ? '\n교통예측 구간 표를 만드는 중' : '') : '')
                + (u.refused_at ? `\n마지막 한도 초과 답: ${u.refused_at}` : '');
        } catch (e) { /* 서버를 다시 켜기 전(주소 없음)이거나 잠깐 실패 — 다음 차례에 */ }
        const box = el('at-its-use'); if (box) { box.textContent = itsUse.text || ''; box.title = itsUse.tip || ''; }
    }
    // 지금 탭에 맞게 지도를 차린다: 나라 탭이면 전세계 지도(벡터)를 숨기고 그 나라 지도를 깔고 그 나라 둘레에 묶는다. changed: 탭이 바뀌었는가, instant: 움직임 없이 바로
    function applyRegion(changed, instant) {
        const r = regionOf(state.region), own = !!ownBases(r[0]);
        worldLayers.forEach(({ id, vis }) => { if (id !== 'background' && map.getLayer(id)) map.setLayoutProperty(id, 'visibility', own ? 'none' : vis); });
        try { map.setProjection({ type: r[0] === 'world' && state.globe ? 'globe' : 'mercator' }); } catch (e) { /* 지구본을 못 쓰는 브라우저 */ }
        el('at-globe').classList.toggle('on', !!state.globe);
        map.setMaxBounds(null); map.setMinZoom(own ? r[5] : 0);
        el('at-bases').innerHTML = baseList().map((b) => `<button type="button" class="chip" data-base="${b.id}" title="${esc(b.note || b.credit || '')}">${esc(b.name)}</button>`).join('');
        setBase(own ? state.baseOf[r[0]] : state.base);
        if (r[2]) { map.setMaxBounds(r[4]); map.fitBounds(r[2], { padding: fitPad(), duration: instant ? 0 : 700 }); }
        else if (changed) map.jumpTo({ center: state.view.center, zoom: state.view.zoom });
        paintRegion();
    }
    function setRegion(id) {
        const next = regionOf(id), prev = state.region;
        if (!booted) return;
        map.stop();  // 움직이던 지도를 멈춘다 (멈출 때 나는 '다 움직임' 알림이 아직 앞 탭의 것으로 처리되게, 탭을 바꾸기 전에)
        const changed = next[0] !== prev, preset = presetOf(next[0]);
        if (changed) state.sel[prev] = Object.assign({}, state.on);
        if (changed || preset) {
            // 켤 레이어를 정해 둔 탭은 고를 때마다(켜진 탭을 다시 눌러도) 그것만 켠다. 정해 두지 않은 탭은 처음엔 전세계 탭에서 켜 둔 것을 물려받고 그 뒤로는 탭마다 따로 기억한다
            const want = preset ? presetOn(preset) : Object.assign({}, state.sel[next[0]] || (prev === 'world' ? state.on : state.sel.world || state.on));
            // 처음 들어가는 탭이 물려받은 켜기 상태에서, 그 탭 전용(tabs) 레이어는 물려준 탭에선 못 켜는 것이라 '꺼짐'으로 적혀 있다 → 기본 켬(on)을 따른다 (2026-10-27)
            const from = preset || state.sel[next[0]] ? null : (prev === 'world' || state.sel.world ? 'world' : prev);
            if (changed) { state.region = next[0]; delete state.sel[next[0]]; pick(null); }
            conf.layers.forEach((l) => {
                if (l.kind === 'switch') return;  // 켜기·끄기 칸은 탭과 상관없이 따로 기억한다 (swOn)
                if (!allowed(l)) want[l.id] = false; else if (l.on && (!(l.id in want) || (from && l.tabs && !l.tabs.includes(from)))) want[l.id] = true;
                if (!!want[l.id] !== !!state.on[l.id]) turn(l, !!want[l.id]);
            });
        }
        applyRegion(changed, false);
        renderLayers(); save();
        say(`${next[1]} 지도`);
    }
    const visible = () => booted && (typeof onPage !== 'function' || onPage('atlas')) && (!document.hidden || Atlas.force);
    function shown() { if (map) { map.resize(); tick(true); } }

    // 아이콘: 흰색 모양을 만들어 두고 지도에서 색을 입힌다 (위쪽이 진행 방향)
    // 색 네모 + 글자 표지 그림: 이름이 'bdg|글자|색[|w]' 인 그림을 지도가 찾으면 그 자리에서 그려 넣는다 (w = 흰 테두리).
    // 레이어의 badge 설정과 지진 창(atlas_quake.js)의 관측점 진도가 같이 쓴다 (2026-10-27 사용자: 동그라미 대신 색깔과 숫자로)
    function badgeImage(e) {
        const name = e && e.id; if (!name || !name.startsWith('bdg|') || map.hasImage(name)) return;
        const [, text, color, ring] = name.split('|'), k = 2, cv = document.createElement('canvas'), g = cv.getContext('2d');
        g.font = `bold ${11 * k}px sans-serif`;
        const w = Math.max(16, Math.ceil(g.measureText(text).width / k) + 8), h = 16;
        cv.width = w * k; cv.height = h * k;
        const rgb = (() => { const t = document.createElement('canvas').getContext('2d'); t.fillStyle = color || '#888'; const s = t.fillStyle; if (s[0] === '#') return [1, 3, 5].map((i) => parseInt(s.slice(i, i + 2), 16)); return (s.match(/[\d.]+/g) || [136, 136, 136]).slice(0, 3).map(Number); })();
        const light = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2] > 150;
        const r = 3 * k, x0 = k, y0 = k, x1 = cv.width - k, y1 = cv.height - k;
        g.beginPath(); g.moveTo(x0 + r, y0); g.arcTo(x1, y0, x1, y1, r); g.arcTo(x1, y1, x0, y1, r); g.arcTo(x0, y1, x0, y0, r); g.arcTo(x0, y0, x1, y0, r); g.closePath();
        g.fillStyle = color || '#888'; g.fill(); g.lineWidth = ring ? 2 * k : k; g.strokeStyle = ring ? '#ffffff' : 'rgba(0,0,0,.85)'; g.stroke();
        g.font = `bold ${11 * k}px sans-serif`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = light ? '#000' : '#fff';
        g.fillText(text, cv.width / 2, cv.height / 2 + 0.5 * k);
        map.addImage(name, g.getImageData(0, 0, cv.width, cv.height), { pixelRatio: k });
    }
    function icons() {
        const shapes = {
            plane: (g) => { g.moveTo(32, 4); g.lineTo(37, 24); g.lineTo(60, 40); g.lineTo(60, 46); g.lineTo(37, 39); g.lineTo(36, 52); g.lineTo(44, 58); g.lineTo(44, 62); g.lineTo(32, 59); g.lineTo(20, 62); g.lineTo(20, 58); g.lineTo(28, 52); g.lineTo(27, 39); g.lineTo(4, 46); g.lineTo(4, 40); g.lineTo(27, 24); },
            ship: (g) => { g.moveTo(32, 4); g.lineTo(46, 26); g.lineTo(46, 58); g.lineTo(18, 58); g.lineTo(18, 26); },
            tri: (g) => { g.moveTo(32, 6); g.lineTo(58, 54); g.lineTo(6, 54); },
            arrow: (g) => { g.moveTo(32, 2); g.lineTo(48, 28); g.lineTo(37, 28); g.lineTo(37, 62); g.lineTo(27, 62); g.lineTo(27, 28); g.lineTo(16, 28); },
            sat: (g) => { g.rect(24, 24, 16, 16); g.rect(4, 27, 16, 10); g.rect(44, 27, 16, 10); },
            cam: (g) => { g.rect(8, 20, 34, 26); g.moveTo(44, 30); g.lineTo(58, 20); g.lineTo(58, 46); g.lineTo(44, 36); },
            star: (g) => { for (let i = 0; i < 10; i++) { const r = i % 2 ? 12 : 28, a = Math.PI * i / 5 - Math.PI / 2; g[i ? 'lineTo' : 'moveTo'](32 + r * Math.cos(a), 32 + r * Math.sin(a)); } }
        };
        Object.entries(shapes).forEach(([name, draw]) => {
            const c = document.createElement('canvas'); c.width = c.height = 64;
            const g = c.getContext('2d'); g.fillStyle = '#fff'; g.beginPath(); draw(g); g.closePath(); g.fill();
            map.addImage('at-' + name, g.getImageData(0, 0, 64, 64), { sdf: true, pixelRatio: 2 });
        });
    }

    // ---------------------------------------------------------------- 바탕 지도
    function setBase(id) {
        const list = baseList(), base = list.find((b) => b.id === id) || list[0];
        if (ownBases(state.region)) state.baseOf[state.region] = base.id; else state.base = base.id;
        save();
        ['at-base2', 'at-base'].forEach((k) => { if (map.getLayer(k)) map.removeLayer(k); if (map.getSource(k)) map.removeSource(k); });
        const full = (tiles) => tiles.map((t) => (t.startsWith('/') ? location.origin + t : t));  // 우리 서버를 거치는 타일(/api/…)은 주소를 온전히
        const put = (k, tiles, paint) => { map.addSource(k, { type: 'raster', tiles: full(tiles), tileSize: 256, minzoom: base.minzoom || 0, maxzoom: base.maxzoom || 18, attribution: base.credit || '' }); map.addLayer({ id: k, type: 'raster', source: k, paint: paint || {} }, 'z-base'); };
        if (base.tiles) put('at-base', base.tiles, base.paint);
        if (base.over) put('at-base2', base.over);  // 위성 사진 위의 지명·도로 같은 겹침 그림
        const chips = el('at-bases'); if (chips) chips.querySelectorAll('.chip').forEach((b) => b.classList.toggle('on', b.dataset.base === base.id));
    }
    function dem() { if (!map.getSource('at-dem')) map.addSource('at-dem', { type: 'raster-dem', tiles: ['https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png'], encoding: 'terrarium', tileSize: 256, maxzoom: 13, attribution: 'Mapzen Terrain Tiles' }); }
    function setGlobe(on) { if (state.region !== 'world') return; if (on && wxKind) setWeather(''); state.globe = on; save(); try { map.setProjection({ type: on ? 'globe' : 'mercator' }); } catch (e) { say('이 브라우저에서는 지구본을 쓸 수 없습니다'); } el('at-globe').classList.toggle('on', on); }
    function setRelief(on) { state.relief = on; save(); try { if (on) { dem(); map.setTerrain({ source: 'at-dem', exaggeration: 1.6 }); if (map.getPitch() < 20) map.easeTo({ pitch: 55 }); } else { map.setTerrain(null); map.easeTo({ pitch: 0 }); } } catch (e) { say('입체 지형을 켜지 못했습니다'); } el('at-relief').classList.toggle('on', on); }
    // 기상 겹치기: Windy가 제공하는 끼워 넣기 지도를 같은 중심·배율로 지도 위에 반투명하게 얹는다. 두 지도가 같은 투영이라 배율이 정수 단계일 때 정확히 겹친다
    const WINDY = [['', '기상 겹치기 없음'], ['wind', '바람 (움직임)'], ['gust', '돌풍'], ['rain', '비·뇌우'], ['temp', '기온'], ['clouds', '구름'], ['waves', '파도'], ['currents', '해류'], ['pressure', '기압'], ['pm2p5', '초미세먼지'], ['cape', '대기 불안정'], ['ships', '선박 (VesselFinder 지도)']];
    let wxKind = '', wxTimer = 0;
    function setWeather(kind) {
        wxKind = kind; el('at-wx').value = kind; el('at-wx-frame').hidden = !kind;
        if (!kind) { el('at-wx-frame').src = 'about:blank'; return; }
        if (state.globe) setGlobe(false);
        if (state.relief) setRelief(false);
        syncWeather(true);
    }
    function syncWeather(now) {
        if (!wxKind) return;
        const z = map.getZoom(), snapped = Math.min(10, Math.max(2, Math.round(z)));
        if (Math.abs(z - snapped) > 0.01 || map.getPitch() || map.getBearing()) return map.easeTo({ zoom: snapped, pitch: 0, bearing: 0, duration: 250 });  // 맞춘 뒤 다시 불린다
        clearTimeout(wxTimer);
        wxTimer = setTimeout(() => {
            const c = map.getCenter(), frame = el('at-wx-frame');
            const boat = wxKind === 'ships';  // 선박 지도는 밝은 바탕이라 뒤집어 어둡게 하고 밝은 것만 얹는다
            frame.classList.toggle('boat', boat); frame.onload = () => { frame.style.opacity = boat ? 0.9 : 0.55; };
            frame.src = boat ? `https://www.vesselfinder.com/aismap?zoom=${snapped + 1}&lat=${c.lat.toFixed(4)}&lon=${c.lng.toFixed(4)}&width=100%25&height=${frame.clientHeight || 600}&names=true&mmsi=0&track=false&fleet=false&clicktoact=false&store_pos=false&ra=${encodeURIComponent(location.origin)}`
                : `https://embed.windy.com/embed2.html?lat=${c.lat.toFixed(4)}&lon=${c.lng.toFixed(4)}&detailLat=${c.lat.toFixed(4)}&detailLon=${c.lng.toFixed(4)}&zoom=${snapped + 1}&level=surface&overlay=${wxKind}&product=ecmwf&menu=&message=&marker=&calendar=now&pressure=&type=map&location=coordinates&detail=&metricWind=default&metricTemp=default&radarRange=-1`;
        }, now ? 0 : 700);
    }
    // 기상 지구본: earth.nullschool.net을 이 자리에 띄운다. 그쪽 화면이라 우리 표시(항공기 등)는 그 위에 보이지 않는다
    const NULLSCHOOL = [['wind/surface/level', '바람'], ['wind/surface/level/overlay=temp', '기온'], ['wind/surface/level/overlay=relative_humidity', '습도'], ['wind/surface/level/overlay=precip_3hr', '강수'],
        ['wind/surface/level/overlay=mean_sea_level_pressure', '기압'], ['wind/isobaric/250hPa', '제트기류'], ['ocean/surface/currents', '해류'], ['ocean/primary/waves/overlay=significant_wave_height', '파도'],
        ['ocean/surface/currents/overlay=sea_surface_temp', '수온'], ['chem/surface/level/overlay=cosc', '일산화탄소'], ['particulates/surface/level/overlay=pm2.5', '초미세먼지']];
    const BOATS = [['boats:vf', 'VesselFinder'], ['boats:mt', 'MarineTraffic']];
    function globeView(on, path) {  // 지도 자리에 다른 사이트의 화면을 띄운다: 기상 지구본(nullschool) 또는 선박 지도
        el('at-ns-box').hidden = !on;
        if (!on) { el('at-ns-frame').src = 'about:blank'; return; }
        globeView.path = path || globeView.path || NULLSCHOOL[0][0];
        const c = map.getCenter(), boats = globeView.path.startsWith('boats:'), z = Math.min(16, Math.max(3, Math.round(map.getZoom()) + 1));
        el('at-ns-bar').innerHTML = (boats ? BOATS : NULLSCHOOL).map(([id, name]) => `<button type="button" class="chip${id === globeView.path ? ' on' : ''}" data-ns="${id}">${name}</button>`).join('') + '<button type="button" class="chip" data-ns="close">✕ 지도로 돌아가기</button>';
        el('at-ns-frame').src = globeView.path === 'boats:vf' ? `https://www.vesselfinder.com/aismap?zoom=${z}&lat=${c.lat.toFixed(4)}&lon=${c.lng.toFixed(4)}&width=100%25&height=${el('at-ns-box').clientHeight - 40}&names=true&mmsi=0&track=false&fleet=false&clicktoact=false&store_pos=false&ra=${encodeURIComponent(location.origin)}`
            : globeView.path === 'boats:mt' ? `https://www.marinetraffic.com/en/ais/embed/zoom:${z}/centery:${c.lat.toFixed(4)}/centerx:${c.lng.toFixed(4)}/maptype:4/shownames:true/mmsi:0/shipid:0/fleet:/fleet_id:/vtypes:/showmenu:/remember:false`
            : `https://earth.nullschool.net/#current/${globeView.path}/orthographic=${c.lng.toFixed(2)},${c.lat.toFixed(2)},${Math.round(Math.min(4000, Math.max(250, 140 * Math.pow(2, map.getZoom() - 1))))}`;
    }
    function say(text) { const m = el('at-msg'); if (!m) return; m.textContent = text; clearTimeout(say.timer); say.timer = setTimeout(() => { m.textContent = ''; }, 6000); }

    // ---------------------------------------------------------------- 레이어 그리기
    const ids = (l) => ['-cl', '-cn', '', '-lb'].map((s) => 'a-' + l.id + s);
    function colorOf(l) {
        if (l.kind === 'flights') return ['case', ['!=', ['coalesce', ['get', 'sanc'], ''], ''], '#ff00ff', ['==', ['get', 'mil'], 1], '#ff4444', ['==', ['get', 'ground'], 1], '#777777', ['interpolate', ['linear'], ['get', 'alt'], 0, '#ff8c42', 10000, '#e6d35c', 25000, '#22dd66', 40000, '#00bfff']];
        if (l.colorProp) return ['coalesce', ['get', l.colorProp], l.color || '#00bfff'];
        if (l.colorScale) { const e = ['interpolate', ['linear'], ['to-number', ['get', l.colorScale.prop], l.colorScale.stops[0][0]]]; l.colorScale.stops.forEach(([v, c]) => e.push(v, c)); return e; }
        if (!l.colorBy) return l.color || '#ffb000';
        const e = ['match', ['to-string', ['get', l.colorBy.prop]]]; Object.entries(l.colorBy.map).forEach(([k, v]) => e.push(k, v)); e.push(l.colorBy.other || '#aaaaaa'); return e;
    }
    function sizeOf(l, fallback) {
        const s = l.size;
        if (s == null) return fallback; if (typeof s === 'number') return s;
        if (s.map) { const e = ['match', ['to-string', ['get', s.prop]]]; Object.entries(s.map).forEach(([k, v]) => e.push(k, v)); e.push(fallback); return e; }
        return ['interpolate', ['linear'], ['to-number', ['get', s.prop], s.in[0]], s.in[0], s.out[0], s.in[1], s.out[1]];
    }
    // 색 네모 + 글자 표지 층 (예: 관측점 진도 '5약', 쓰나미 높이 '3m') — 그림은 badgeImage 가 그때그때 만든다 (2026-10-27).
    // l.badge = { text: 글자 칸, sort: 겹칠 때 먼저 자리 잡을 큰 값 칸, ring: 참이면 흰 테두리 칸, skip: 표지 없이 점만 둘 글자, overlap: 겹쳐도 다 그림 }
    function badges(l, lid, src, filter, color) {
        const b = l.badge, f = b.skip != null ? ['all', filter, ['!=', ['to-string', ['get', b.text]], String(b.skip)]] : filter;
        map.addLayer({ id: lid, type: 'symbol', source: src, filter: f, layout: {
            'icon-image': ['concat', 'bdg|', ['to-string', ['get', b.text]], '|', ['to-string', color], b.ring ? ['case', ['to-boolean', ['get', b.ring]], '|w', ''] : ''],
            'icon-size': ['interpolate', ['linear'], ['zoom'], 3, 0.75, 7, 1, 11, 1.2], 'icon-allow-overlap': !!b.overlap, 'icon-padding': 1,
            'symbol-sort-key': b.sort ? ['-', 0, ['to-number', ['get', b.sort], 0]] : 0 } });  // 겹치면 큰 값(센 곳)부터 자리를 잡고, 가려진 곳은 작은 점만
    }
    function drop(l) { ids(l).concat(['a-' + l.id + '-ln', 'a-' + l.id + '-dot']).forEach((id) => { if (map.getLayer(id)) map.removeLayer(id); }); if (map.getSource('a-' + l.id)) map.removeSource('a-' + l.id); }
    function draw(l, data) {  // 자료(GeoJSON)를 지도에 올린다. 이미 올라가 있으면 자료만 바꾼다
        const id = 'a-' + l.id, src = map.getSource(id);
        if (src) { src.setData(data); return; }
        map.addSource(id, Object.assign({ type: 'geojson', data }, l.cluster ? { cluster: true, clusterRadius: 42, clusterMaxZoom: 10 } : {}));
        const color = colorOf(l), zoomed = (k) => ['interpolate', ['linear'], ['zoom'], 1, 0.45 * k, 6, 0.75 * k, 11, 1.1 * k];
        if (l.kind === 'lines') {  // badge 가 있으면 같은 자료의 점(Point)에 표지를 (예: 쓰나미 구역 선 + 구역마다 예상 높이)
            map.addLayer({ id, type: 'line', source: id, filter: l.badge ? ['!=', ['geometry-type'], 'Point'] : ['all'], layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: { 'line-color': color, 'line-width': l.width || 1.2, 'line-opacity': l.opacity || 0.8 } }, 'z-line');
            if (l.badge) badges(l, id + '-lb', id, ['==', ['geometry-type'], 'Point'], color);
            return;
        }
        if (l.kind === 'fill' || l.kind === 'h3' || l.kind === 'daynight') {
            map.addLayer({ id, type: 'fill', source: id, paint: { 'fill-color': l.kind === 'h3' ? ['step', ['get', 'ratio'], '#e6d35c', 0.1, '#ff4444'] : l.kind === 'daynight' ? '#000814' : color, 'fill-opacity': l.opacity || (l.kind === 'daynight' ? 0.38 : 0.3) } }, 'z-fill');
            if (l.kind !== 'daynight') map.addLayer({ id: id + '-ln', type: 'line', source: id, paint: { 'line-color': l.kind === 'h3' ? '#ff8c42' : color, 'line-width': 0.8, 'line-opacity': 0.7 } }, 'z-fill');
            return;
        }
        if (l.cluster) {
            map.addLayer({ id: id + '-cl', type: 'circle', source: id, filter: ['has', 'point_count'], paint: { 'circle-color': l.color || '#ffb000', 'circle-opacity': 0.75, 'circle-radius': ['step', ['get', 'point_count'], 9, 10, 12, 50, 16, 300, 21], 'circle-stroke-color': '#000', 'circle-stroke-width': 1 } });
            map.addLayer({ id: id + '-cn', type: 'symbol', source: id, filter: ['has', 'point_count'], layout: { 'text-field': ['get', 'point_count_abbreviated'], 'text-font': FONT, 'text-size': 11, 'text-allow-overlap': true }, paint: { 'text-color': '#000' } });
        }
        const single = l.cluster ? ['!', ['has', 'point_count']] : ['all'];
        if (l.badge) { map.addLayer({ id: id + '-dot', type: 'circle', source: id, filter: single, paint: { 'circle-color': color, 'circle-radius': 2.2, 'circle-stroke-color': '#000', 'circle-stroke-width': 0.5 } }); badges(l, id, id, single, color); return; }
        if (l.icon) map.addLayer({ id, type: 'symbol', source: id, filter: single, layout: { 'icon-image': 'at-' + l.icon, 'icon-size': zoomed(typeof l.size === 'number' ? l.size : 1), 'icon-rotate': l.rotate ? ['to-number', ['get', l.rotate], 0] : 0,
            'icon-rotation-alignment': 'map', 'icon-allow-overlap': true, 'icon-ignore-placement': true }, paint: { 'icon-color': color, 'icon-opacity': l.opacity || 1, 'icon-halo-color': l.id === 'ships' ? ['case', ['!=', ['coalesce', ['get', 'sanc'], ''], ''], '#ff00ff', '#000'] : '#000', 'icon-halo-width': l.id === 'ships' ? ['case', ['!=', ['coalesce', ['get', 'sanc'], ''], ''], 3, 1] : 1 } });
        else map.addLayer({ id, type: 'circle', source: id, filter: single, minzoom: (!l.view && l.minzoom) || 0, paint: { 'circle-color': color, 'circle-radius': sizeOf(l, 4), 'circle-opacity': l.opacity || 0.85, 'circle-stroke-color': '#000', 'circle-stroke-width': l.quiet ? 0 : 0.6 } });
        const label = l.kind === 'flights' ? 'cs' : l.label;
        if (label) map.addLayer({ id: id + '-lb', type: 'symbol', source: id, filter: single, minzoom: l.kind === 'flights' ? 7 : l.kind === 'sats' ? 3 : l.labelzoom || 0,
            layout: { 'text-field': ['get', label], 'text-font': FONT, 'text-size': 11, 'text-offset': [0, 1.2], 'text-anchor': 'top', 'text-optional': true, 'text-max-width': 12 }, paint: { 'text-color': '#e8e8e8', 'text-halo-color': '#000', 'text-halo-width': 1.4 } });
    }
    const points = (cols, rows) => ({ type: 'FeatureCollection', features: rows.map((r, i) => { const p = { _i: i }; for (let k = 2; k < cols.length; k++) p[cols[k]] = r[k]; return { type: 'Feature', geometry: { type: 'Point', coordinates: [r[0], r[1]] }, properties: p }; }) });

    // ---------------------------------------------------------------- 자료 받기
    function request(l) {
        if (l.kind === 'flights') { const b = map.getBounds(); return `live/flights?w=${b.getWest().toFixed(2)}&s=${b.getSouth().toFixed(2)}&e=${b.getEast().toFixed(2)}&n=${b.getNorth().toFixed(2)}`; }
        if (l.view === 'bbox') { const b = map.getBounds(); return `${l.src}?w=${b.getWest().toFixed(2)}&s=${b.getSouth().toFixed(2)}&e=${b.getEast().toFixed(2)}&n=${b.getNorth().toFixed(2)}&z=${map.getZoom().toFixed(1)}`; }
        if (l.view === 'point') { const c = map.getCenter(), far = map.getBounds().getNorthEast(), km = c.distanceTo(far) / 1000; return `${l.src}?lat=${c.lat.toFixed(2)}&lon=${c.lng.toFixed(2)}&r=${Math.round(Math.min(250, Math.max(10, km)))}`; }
        return l.src;
    }
    async function pull(l, moved) {
        const s = live[l.id] = live[l.id] || {};
        if (s.busy || !state.on[l.id]) return;
        if (l.minzoom && map.getZoom() < l.minzoom && l.view) { s.note = `${l.minzoom}단계 이상으로 가까이 보면 표시`; s.rows = []; if (map.getSource('a-' + l.id)) draw(l, EMPTY); return renderCount(l); }
        s.busy = true; if (!s.rows) { s.note = '받는 중'; renderCount(l); }
        try {
            const url = request(l), once = !l.every && !l.view && l.kind !== 'flights';
            const body = once ? await (sets[url] = sets[url] || getJSON(API + url)) : await getJSON(API + url);
            if (!state.on[l.id]) return;
            s.at = Date.now(); s.every = body.loading ? 15 : body.every || l.every; s.note = body.need ? '열쇠 필요' : body.loading ? '모으는 중' : '';  // 서버가 아직 모으는 중이면 15초 뒤에 다시 묻는다
            if (l.kind === 'countries') { s.values = body; paintCountries(l); s.count = Object.keys(body).length; }
            else if (l.kind === 'radar') { rasterOn(l, [body.tiles], 7); s.count = null; s.note = ago(body.ts); }
            else if (l.kind === 'h3') { await script(LIB.h3); s.rows = body.rows; s.count = body.rows.length; s.note = body.day; draw(l, cells(body.rows)); }
            else if (body.type === 'FeatureCollection') { s.count = body.features.length; s.geo = body; draw(l, body); }
            else {
                let rows = body.rows; if (l.only) { const k = body.cols.indexOf(l.only.prop); rows = rows.filter((r) => (l.only.min != null ? r[k] != null && r[k] >= l.only.min : r[k] === l.only.is)); }
                if (l.colorScale) { const k = body.cols.indexOf(l.colorScale.prop); if (k >= 0) rows = rows.filter((r) => r[k] != null); }
                s.cols = body.cols; s.rows = rows; s.count = body.shown && body.shown > rows.length ? body.shown : rows.length;
                s.feats = null; s.age = body.ts && (MOVERS[l.id] || l.kind === 'flights') ? Math.min(900, Math.max(0, Date.now() / 1000 - body.ts)) : 0;  // 받은 자료가 몇 초 전의 것인지 (움직임을 이어 그릴 때 쓴다)
                if (l.kind === 'flights') { s.world = !!body.world; s.limit = body.limit || 12; s.note = s.world ? `전 세계 한 장 · ${Math.round(body.every || 900) >= 600 ? '15분마다 (열쇠를 넣으면 30초)' : body.every + '초마다'} · 가까이 보면 더 자주` : `${body.source || ''} · ${body.every || 10}초마다`; }
                if (body.stream && !/받는 중/.test(body.stream) && !body.web) s.note = body.stream;
                draw(l, points(body.cols, rows));
                if (picked && picked.l === l) track();
                watch(l, s);
            }
            if (l.feed && tab === 'feed') renderSide();
        } catch (err) { const code = (String(err && err.message).match(/ (\d{3})$/) || [])[1]; s.note = `받지 못함${code ? ' (' + code + ')' : ''} · 30초 뒤 다시`; s.failed = Date.now(); if (!l.every && !l.view) delete sets[request(l)]; }
        finally { s.busy = false; renderCount(l); }
    }
    function viewCells() { const b = map.getBounds(), w = (b.getEast() - b.getWest()) * 60 * Math.max(0.2, Math.cos(map.getCenter().lat * Math.PI / 180)), t = (b.getNorth() - b.getSouth()) * 60; return b.getWest() > b.getEast() ? Infinity : Math.max(1, Math.ceil(w / 470)) * Math.max(1, Math.ceil(t / 470)); }  // 서버의 live_flights와 같은 셈: 화면을 덮는 데 드는 원의 수
    const MOVERS = { flights: ['track', 'gs', 40, 100], mil: ['track', 'gs', 40, 100], ships: ['cog', 'sog', 0.5, 300] };  // [방향 칸, 속도 칸(노트), 이 속도 아래는 그대로 둠, 받은 뒤 몇 초까지 이어 그릴지]
    function animate() {  // 새 자료가 오기 전까지, 마지막 속도와 방향 그대로 조금씩 옮겨 그린다. 다음 자료가 오면 실제 위치로 맞춰진다
        animate.n = (animate.n || 0) + 1;
        conf.layers.forEach((l) => {
            const m = MOVERS[l.kind === 'flights' ? 'flights' : l.id], s = live[l.id], src = map.getSource('a-' + l.id);
            if (!m || !s || !s.rows || !s.rows.length || !s.cols || !state.on[l.id] || !src || s.rows.length > 8000 || (s.rows.length > 4000 && animate.n % 2)) return;  // 아주 많을 때(전 세계 선박)는 이어 그리지 않는다
            const dt = (Date.now() - s.at) / 1000 + (s.age || 0), ti = s.cols.indexOf(m[0]), vi = s.cols.indexOf(m[1]), gi = s.cols.indexOf('ground'), ai = s.cols.indexOf('age');
            if (dt > m[3] + 2 && s.frozen) return;  // 자료가 너무 오래됐으면 더 옮기지 않는다
            s.frozen = dt > m[3];
            if (!s.feats) s.feats = points(s.cols, s.rows).features;
            for (let i = 0; i < s.rows.length; i++) {
                const r = s.rows[i], v = r[vi];
                if (!(v > m[2]) || (gi >= 0 && r[gi])) continue;
                const t = Math.min(dt + (ai >= 0 ? r[ai] : 0), m[3]), d = v * t / 3600 / 60, a = r[ti] * Math.PI / 180, lat = r[1] + d * Math.cos(a);  // 그 위치가 찍힌 때부터 지난 시간만큼 (너무 오래된 위치는 더 옮기지 않는다)
                s.feats[i].geometry.coordinates = [r[0] + d * Math.sin(a) / Math.max(0.1, Math.cos(lat * Math.PI / 180)), lat];
            }
            src.setData({ type: 'FeatureCollection', features: s.feats });
            if (picked && picked.l === l) track();
        });
    }
    function tick(moved) {  // 1초마다: 다시 받을 때가 된 레이어를 받는다. 지도를 옮긴 뒤(moved)에는 화면 범위로 받는 레이어를 곧바로 다시 받는다
        const now = new Date();
        if (el('at-clock')) el('at-clock').textContent = `${now.toISOString().slice(11, 19)} UTC · ${now.toLocaleTimeString('ko-KR', { hourCycle: 'h23' })}`;
        if (!visible()) return;
        if (state.region === 'kr' && conf.keys.kma_key && Date.now() - (kmaUse.at || 0) > 60000) kmaUse();
        if (state.region === 'kr' && conf.keys.its_kr_key && Date.now() - (itsUse.at || 0) > 60000) itsUse();
        animate();
        conf.layers.forEach((l) => { try { step(l, moved); } catch (err) { console.warn('[관제]', l.id, err); } });
    }
    function step(l, moved) {
            if (!state.on[l.id]) return;
            const s = live[l.id] || {}, every = (s.every || l.every || 0) * 1000, views = l.view || l.kind === 'flights';
            if (l.kind === 'sats') { if (Date.now() - (s.moved || 0) >= (s.recs && s.recs.length > 2000 ? 3000 : 950)) moveSats(l); if (!s.recs && !s.busy && Date.now() - (s.failed || 0) > 60000) loadSats(l); return; }
            if (l.kind === 'daynight') { if (Date.now() - (s.at || 0) > 120000) { live[l.id] = { at: Date.now() }; draw(l, night()); } return; }
            if (l.kind === 'raster' || l.kind === 'hillshade' || l.kind === 'switch') return;  // switch: 받을 자료가 없는 켜기·끄기 칸 (지진 자동 확대 등)
            if (!s.at && !s.busy) { if (Date.now() - (s.failed || 0) > 30000) pull(l); return; }
            const still = l.kind === 'flights' && s.world && viewCells() > (s.limit || 12);  // 전 세계 한 장은 옮겨도 그대로다
            if ((moved && views && !still && Date.now() - s.at > 1500) || (every && Date.now() - s.at >= every)) pull(l, moved);
    }
    // 켜기·끄기 칸(kind 'switch', 예: 지진 자동 확대)은 레이어와 따로 '끈 적 있음'만 기억한다 — 기본은 켜짐 (나라 전용 칸이 다른 탭에서 꺼진 것으로 기억되지 않게)
    const swOn = (l) => !(state.off && state.off[l.id]);
    function turn(l, on) {
        if (l.kind === 'switch') { state.off = state.off || {}; if (on) delete state.off[l.id]; else state.off[l.id] = true; save(); return renderLayers(); }
        state.on[l.id] = on; save();
        if (!on) { delete live[l.id]; drop(l); if (l.kind === 'raster' || l.kind === 'radar' || l.kind === 'hillshade') rasterOff(l); if (l.kind === 'countries' && map.getLayer('a-' + l.id)) map.removeLayer('a-' + l.id); if (picked && picked.l === l) pick(null); return renderLayers(); }
        if (l.kind === 'raster') rasterOn(l, l.tiles.map((t) => t.replace('{yesterday}', new Date(Date.now() - 86400000).toISOString().slice(0, 10))), l.maxzoom);
        else if (l.kind === 'hillshade') { dem(); map.addLayer({ id: 'a-' + l.id, type: 'hillshade', source: 'at-dem', paint: { 'hillshade-exaggeration': 0.6, 'hillshade-shadow-color': '#000', 'hillshade-highlight-color': '#bbb' } }, 'z-raster'); }
        else tick(false);
        renderLayers();
    }
    function rasterOn(l, tiles, maxzoom) { rasterOff(l); map.addSource('a-' + l.id, { type: 'raster', tiles, tileSize: 256, maxzoom: maxzoom || 18 }); map.addLayer({ id: 'a-' + l.id, type: 'raster', source: 'a-' + l.id, minzoom: l.minzoom || 0, paint: { 'raster-opacity': l.opacity || 0.8 } }, 'z-raster'); }
    function rasterOff(l) { if (map.getLayer('a-' + l.id)) map.removeLayer('a-' + l.id); if (l.kind !== 'hillshade' && map.getSource('a-' + l.id)) map.removeSource('a-' + l.id); }
    async function paintCountries(l) {  // 나라를 값에 따라 칠한다
        if (!map.getSource('at-lands')) map.addSource('at-lands', { type: 'geojson', data: await (sets.lands = sets.lands || getJSON(API + 'set/countries_poly')) });
        const e = ['match', ['get', 'iso']]; let any = false;
        Object.entries(live[l.id].values).forEach(([iso, v]) => { const c = l.scale ? (l.scale.find(([max]) => max == null || v[l.value] < max) || [])[1] : l.colors[String(v[l.value])]; if (c) { e.push(iso, c); any = true; } });
        e.push('rgba(0,0,0,0)');
        if (!state.on[l.id]) return;
        if (map.getLayer('a-' + l.id)) map.setPaintProperty('a-' + l.id, 'fill-color', any ? e : 'rgba(0,0,0,0)');
        else map.addLayer({ id: 'a-' + l.id, type: 'fill', source: 'at-lands', paint: { 'fill-color': any ? e : 'rgba(0,0,0,0)', 'fill-opacity': l.opacity || 0.25 } }, 'z-fill');
    }
    function cells(rows) {  // GPS 교란 칸(H3 번호)을 여섯모 면으로
        const feats = [];
        rows.forEach(([cell, good, bad]) => { const ring = h3.cellToBoundary(cell, true); if (Math.max(...ring.map((p) => p[0])) - Math.min(...ring.map((p) => p[0])) > 180) return; feats.push({ type: 'Feature', properties: { ratio: bad / (good + bad), good, bad, name: `GPS 교란 의심 ${Math.round(100 * bad / (good + bad))}%` }, geometry: { type: 'Polygon', coordinates: [ring] } }); });
        return { type: 'FeatureCollection', features: feats };
    }
    function night() {  // 지금 밤인 쪽을 덮는 면
        const now = new Date(), day = (Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()) - Date.UTC(now.getUTCFullYear(), 0, 0)) / 86400000, g = 2 * Math.PI / 365 * (day - 1 + (now.getUTCHours() - 12) / 24);
        const dec = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g), eot = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
        const sunLon = -15 * (now.getUTCHours() + now.getUTCMinutes() / 60 + eot / 60 - 12), ring = [];
        for (let lon = -180; lon <= 180; lon += 2) ring.push([lon, Math.atan(-Math.cos((lon - sunLon) * Math.PI / 180) / Math.tan(dec)) * 180 / Math.PI]);
        const pole = dec > 0 ? -90 : 90; ring.push([180, pole], [-180, pole], ring[0]);
        return { type: 'FeatureCollection', features: [{ type: 'Feature', properties: {}, geometry: { type: 'Polygon', coordinates: [ring] } }] };
    }

    // ---------------------------------------------------------------- 위성: 궤도 요소를 받아 두고 위치는 여기서 계산한다
    async function loadSats(l) {
        const s = live[l.id] = live[l.id] || {}; s.busy = true; s.note = '받는 중'; renderCount(l);
        try {
            await script(LIB.sat);
            const lists = await Promise.all(l.sats.map((g) => (sets['sat:' + g] = sets['sat:' + g] || getJSON(API + 'live/sats?group=' + g))));
            s.recs = [];
            lists.forEach((body) => body.tle.forEach(([name, l1, l2]) => { try { s.recs.push({ name, rec: satellite.twoline2satrec(l1, l2), id: l1.slice(2, 7).trim(), incl: Number(l2.slice(8, 16)), period: 1440 / Number(l2.slice(52, 63)) }); } catch (e) { /* 깨진 줄 */ } }));
            s.note = ''; s.at = Date.now(); moveSats(l);
        } catch (err) { s.note = '받지 못함 · 1분 뒤 다시'; s.failed = Date.now(); l.sats.forEach((g) => delete sets['sat:' + g]); }
        finally { s.busy = false; renderCount(l); }
    }
    function satAt(r, date) {
        const pv = satellite.propagate(r.rec, date); if (!pv || !pv.position) return null;
        const geo = satellite.eciToGeodetic(pv.position, satellite.gstime(date));
        return [satellite.degreesLong(geo.longitude), satellite.degreesLat(geo.latitude), geo.height, pv.velocity ? Math.hypot(pv.velocity.x, pv.velocity.y, pv.velocity.z) : 0];
    }
    function moveSats(l) {
        const s = live[l.id]; if (!s || !s.recs || !state.on[l.id]) return;
        const date = new Date(); s.moved = Date.now(); s.cols = ['lon', 'lat', 'name', 'alt', 'speed', 'norad', 'incl', 'period']; s.rows = [];
        s.recs.forEach((r) => { const p = satAt(r, date); if (p && isFinite(p[0]) && isFinite(p[1])) s.rows.push([+p[0].toFixed(3), +p[1].toFixed(3), r.name, Math.round(p[2]), +p[3].toFixed(2), r.id, r.incl, Math.round(r.period)]); });
        s.count = s.rows.length;
        draw(Object.assign({}, l, { icon: 'sat', size: l.size || 0.7, label: 'name' }), points(s.cols, s.rows));
        if (picked && picked.l === l) track();
        renderCount(l);
    }
    function orbit(l, norad) {  // 앞으로 한 바퀴의 지상 궤적
        const r = (live[l.id].recs || []).find((x) => x.id === String(norad)); if (!r) return [];
        const lines = [[]], t0 = Date.now(), span = Math.min(r.period, 1440) * 60000;
        for (let k = 0; k <= 120; k++) { const p = satAt(r, new Date(t0 + span * k / 120)); if (!p) continue; const cur = lines[lines.length - 1]; if (cur.length && Math.abs(cur[cur.length - 1][0] - p[0]) > 180) lines.push([]); lines[lines.length - 1].push([p[0], p[1]]); }
        return lines.filter((x) => x.length > 1);
    }

    // ---------------------------------------------------------------- 왼쪽: 레이어 목록
    // 지도 탭(전세계·대한민국·일본) 밑의 분류 탭 (2026-10-26 사용자 "각 하위탭을 선택했을때 하위의하위탭이 동일하게 각각에 대해 나오게"): 레이어 묶음이 곧 분류. 탭마다 따로 기억한다
    const catList = () => conf.groups.filter((g) => conf.layers.some((l) => l.group === g && allowed(l)));
    function catOf() { const c = (state.cat || {})[state.region] || 'all'; return c === 'all' || catList().includes(c) ? c : 'all'; }
    function renderCats() {
        const box = el('at-cats'); if (!box || !conf) return;
        const cur = catOf(), on = (g) => conf.layers.filter((l) => l.group === g && allowed(l) && (l.kind === 'switch' ? swOn(l) : state.on[l.id])).length;
        box.innerHTML = [['all', '전체']].concat(catList().map((g) => [g, g])).map(([v, name]) => { const n = v === 'all' ? 0 : on(v);
            return `<button type="button" class="chip${v === cur ? ' on' : ''}" data-cat="${esc(v)}" title="${v === 'all' ? '모든 분류의 레이어' : esc(name) + ' 레이어만'}">${esc(name)}${n ? `<span class="n">${n}</span>` : ''}</button>`; }).join('');
        const key = state.region + '|' + cur, act = box.querySelector('.chip.on');  // 좁은 화면(한 줄로 옆으로 밀어 봄): 고른 칸이 바뀌었을 때만 그 칸이 보이게 민다
        if (renderCats.key !== key && act && box.scrollWidth > box.clientWidth) { const a = act.getBoundingClientRect(), b = box.getBoundingClientRect(); if (a.left < b.left || a.right > b.right) box.scrollLeft += a.left - b.left - 8; }
        renderCats.key = key;
    }
    function pickCat(v) { state.cat = state.cat || {}; state.cat[state.region] = v; save(); renderLayers(); }
    function renderLayers() {
        if (!conf) return;
        renderCats();
        const cur = catOf();
        el('at-layers').innerHTML = conf.groups.filter((g) => cur === 'all' || g === cur).map((g) => [g, conf.layers.filter((l) => l.group === g && allowed(l))]).filter(([, list]) => list.length).map(([g, list]) => `<h4>${esc(g)}</h4>` + list.map((l) => {
            const missing = l.need && !conf.keys[l.need], sc = l.colorScale, grad = sc ? `linear-gradient(90deg, ${sc.stops.map((s) => s[1]).join(', ')})` : '';
            const dot = grad || l.color || (l.colorBy ? Object.values(l.colorBy.map)[0] : l.kind === 'flights' ? '#22dd66' : '#888');
            return `<label class="at-row${missing && !l.partial ? ' need' : ''}" title="${esc(l.note || '')}"><input type="checkbox" data-id="${l.id}" ${(l.kind === 'switch' ? swOn(l) : state.on[l.id]) ? 'checked' : ''}><span class="dot" style="background:${dot}"></span><span class="name">${esc(l.name)}</span>`
                + `<span class="n" id="at-n-${l.id}">${missing ? esc(l.partial || '열쇠 필요') : ''}</span></label>`
                + (sc && state.on[l.id] ? `<div class="at-scale" title="색 눈금"><i style="background:${grad}"></i><span>${sc.stops[0][0]}</span><span>${sc.stops[Math.floor(sc.stops.length / 2)][0]}</span><span>${sc.stops[sc.stops.length - 1][0]}${esc(sc.unit || '')}</span></div>` : '');
        }).join('')).join('');
        conf.layers.forEach(renderCount);
        const keys = Object.entries(conf.keys);
        el('at-keys').innerHTML = `<div class="at-keybox" title="무료 열쇠를 발급받아 서버의 data/settings.json에 넣으면 켜진다 (다시 켤 필요 없이 10초 안에 반영)">열쇠 ${keys.filter(([, v]) => v).length}/${keys.length} · `
            + keys.map(([k, v]) => `<span class="${v ? 'ok' : 'no'}" title="${esc(KEY_HELP[k] || '')}에서 발급">${esc(k)}</span>`).join(' ')
            + ` <button type="button" class="at-keyput" data-keyput="1" title="열쇠를 이 화면에서 넣는다 — 서버의 data/settings.json 에 저장되고 넣은 값은 다시 보여 주지 않는다">열쇠 넣기</button>` + `<div id="at-kma-use" title="${esc(kmaUse.tip || '')}">${esc(kmaUse.text || '')}</div><div id="at-its-use" title="${esc(itsUse.tip || '')}">${esc(itsUse.text || '')}</div></div>`;
        el('at-count').textContent = `${conf.layers.filter((l) => state.on[l.id]).length}개 켬`;
    }
    // 열쇠 넣기 (2026-10-27 사용자 "그거 열쇠넣는줄 만들어줘봐"): 고르고 · 붙여 넣고 · 저장 → POST keys (서버가 KEYS 에 있는 이름만 받는다)
    function keyForm(show) {
        let f = el('at-keyform');
        if (!f) {
            f = document.createElement('div'); f.id = 'at-keyform'; f.className = 'at-keyform'; f.hidden = true;
            el('at-keys').insertAdjacentElement('afterend', f);
            f.onclick = (ev) => {
                const a = ev.target.dataset && ev.target.dataset.kf;
                if (a === 'close') { f.hidden = true; return; }
                if (a !== 'save' && a !== 'clear') return;
                const name = el('at-kf-name').value, value = a === 'clear' ? '' : el('at-kf-val').value.trim(), msg = el('at-kf-msg');
                if (a === 'save' && !value) { msg.textContent = '열쇠를 붙여 넣어 주세요'; return; }
                if (a === 'clear' && !confirm(`${name} 열쇠를 지울까요?`)) return;
                msg.textContent = '저장하는 중...';
                fetch(API + 'keys', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, value }) })
                    .then((r) => r.json().then((b) => ({ ok: r.ok, b })))
                    .then(({ ok, b }) => {
                        if (!ok) { msg.textContent = '저장하지 못했습니다: ' + (b.detail || ''); return; }
                        conf.keys[name] = b.set; el('at-kf-val').value = ''; renderLayers(); keyOptions(); keyHelp();
                        msg.textContent = b.set ? `${name} 저장함 — 10초 안에 반영 (다시 켤 필요 없음)` : `${name} 지움`;
                    }).catch(() => { msg.textContent = '저장하지 못했습니다 (서버 연결)'; });
            };
            f.onchange = (ev) => { if (ev.target.id === 'at-kf-name') keyHelp(); };
        }
        f.hidden = !show; if (!show) return;
        f.innerHTML = `<div class="at-kf-row"><select id="at-kf-name"></select></div><div class="at-kf-help" id="at-kf-help"></div>`
            + `<div class="at-kf-row"><input id="at-kf-val" type="password" autocomplete="off" spellcheck="false" placeholder="열쇠를 붙여 넣기 (값은 다시 보이지 않음)"></div>`
            + `<div class="at-kf-row"><button type="button" data-kf="save">저장</button><button type="button" data-kf="clear">지우기</button><button type="button" data-kf="close">닫기</button></div><div class="at-kf-msg" id="at-kf-msg"></div>`;
        keyOptions(); keyHelp(); el('at-kf-val').focus();
    }
    function keyOptions() {
        const sel = el('at-kf-name'); if (!sel) return;
        const cur = sel.value, names = Object.keys(conf.keys), first = ['ioc_slsmf_key'].find((k) => k in conf.keys && !conf.keys[k]) || names.find((k) => !conf.keys[k]) || names[0];  // 비어 있는 조위계 열쇠부터
        sel.innerHTML = names.map((k) => `<option value="${esc(k)}">${conf.keys[k] ? '● ' : '○ '}${esc(k)} — ${esc((conf.key_for || {})[k] || '')}</option>`).join('');
        sel.value = cur && names.includes(cur) ? cur : first;
    }
    function keyHelp() { const n = el('at-kf-name') && el('at-kf-name').value, b = el('at-kf-help'); if (b) b.textContent = n ? `발급: ${KEY_HELP[n] || '-'} · 지금 ${conf.keys[n] ? '넣어 둔 값 있음 (새로 넣으면 바뀜)' : '비어 있음'}` : ''; }
    function renderCount(l) {
        const box = el('at-n-' + l.id), s = live[l.id]; if (!box) return;
        const missing = l.need && !conf.keys[l.need];
        if (!state.on[l.id]) { box.textContent = missing ? l.partial || '열쇠 필요' : ''; return; }
        box.textContent = !s ? '' : [s.count != null ? s.count.toLocaleString('en-US') : '', s.note || (missing && l.partial) || ''].filter(Boolean).join(' · ');
    }

    // ---------------------------------------------------------------- 지도에서 가리키기·누르기
    const hit = (point) => { const layers = conf.layers.filter((l) => state.on[l.id]).flatMap((l) => ids(l)).filter((id) => map.getLayer(id)); return layers.length ? map.queryRenderedFeatures([[point.x - 4, point.y - 4], [point.x + 4, point.y + 4]], { layers }) : []; };
    const owner = (f) => layer(f.layer.id.replace(/^a-/, '').replace(/-(cl|cn|lb|ln)$/, ''));
    function hover(ev) {
        const p = ev.lngLat; el('at-pos').textContent = `${Math.abs(p.lat).toFixed(3)}°${p.lat >= 0 ? 'N' : 'S'} ${Math.abs(p.lng).toFixed(3)}°${p.lng >= 0 ? 'E' : 'W'}`;
        if (Date.now() - tipAt < 60) return; tipAt = Date.now();
        const f = hit(ev.point)[0], tip = el('map-tip');
        map.getCanvas().style.cursor = f ? 'pointer' : '';
        if (!f) { tip.hidden = true; return; }
        const l = owner(f), q = f.properties;
        tip.innerHTML = q.point_count ? `<b>${esc(l.name)}</b> ${q.point_count}건<br><span class="dim">눌러서 ${l.action === 'news' ? '목록 보기' : '펼치기'}</span>`
            : `<b>${esc(String(q[l.title || 'name'] || q.cs || q.name || l.name))}</b>${l.show && q[l.show[0]] != null ? ` <b style="color:var(--text-accent)">${esc(String(q[l.show[0]]))}${esc(l.show[1] || '')}</b>` : ''}<br><span class="dim">${esc(l.name)}${q.kind ? ' · ' + esc(String(q.kind)) : ''}${q.ts ? ' · ' + ago(q.ts) : ''}</span>`;
        placeTip(tip, ev.originalEvent);
    }
    function click(ev) {
        const f = hit(ev.point)[0];
        if (!f) return;
        const l = owner(f), q = f.properties;
        if (q.point_count) {
            if (l.action === 'news') return map.getSource('a-' + l.id).getClusterLeaves(q.cluster_id, 60, 0).then((leaves) => { showTab('detail'); listNews(l, leaves.map((x) => x.properties), f.geometry.coordinates); });
            return map.getSource('a-' + l.id).getClusterExpansionZoom(q.cluster_id).then((z) => map.easeTo({ center: f.geometry.coordinates, zoom: z + 0.5 }));
        }
        pick({ l, q, at: f.geometry.type === 'Point' ? f.geometry.coordinates.slice() : [ev.lngLat.lng, ev.lngLat.lat] });
    }
    function pick(next) {  // 고른 대상: 흰 고리로 표시하고 오른쪽에 상세를 띄운다
        picked = next; if (hls) { hls.destroy(); hls = null; }
        if (next) { next.trail = [next.at.slice()]; showTab('detail'); }
        ring(); renderSide();
    }
    function ring(extra) { const feats = picked ? [{ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: picked.at } }] : []; (extra || (picked && picked.lines) || []).forEach((c) => feats.push({ type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: c } })); map.getSource('at-pick').setData({ type: 'FeatureCollection', features: feats }); }
    function track() {  // 움직이는 대상(항공기·배·위성)은 위치가 바뀔 때마다 고리를 옮기고 지나온 길을 잇는다
        const s = live[picked.l.id], key = picked.l.kind === 'sats' ? 'norad' : picked.l.kind === 'flights' || picked.l.id === 'mil' ? 'hex' : picked.l.id === 'ships' ? 'mmsi' : null;
        if (!key || !s || !s.rows) return;
        const k = s.cols.indexOf(key), i = s.rows.findIndex((r) => String(r[k]) === String(picked.q[key])); if (i < 0) return;
        const row = s.rows[i], at = s.feats && s.feats[i] ? s.feats[i].geometry.coordinates : [row[0], row[1]];
        picked.at = [at[0], at[1]]; s.cols.forEach((c, n) => { if (n > 1) picked.q[c] = row[n]; });
        const last = picked.trail[picked.trail.length - 1]; if (Math.abs(last[0] - at[0]) + Math.abs(last[1] - at[1]) > 0.002) { picked.trail.push([at[0], at[1]]); if (picked.trail.length > 600) picked.trail.shift(); }
        ring((picked.lines || []).concat(picked.l.kind === 'sats' ? [] : [picked.trail]));
        if (picked.follow) map.easeTo({ center: picked.at, duration: 900, easing: (x) => x });
        const box = el('at-facts'); if (box && tab === 'detail' && Date.now() - (track.shown || 0) > 2500) { track.shown = Date.now(); box.innerHTML = facts(picked.l, picked.q); }
    }

    // ---------------------------------------------------------------- 관심 구역: 그 안에 새로 들어온 것을 알린다 (이 탭을 열어 둔 동안)
    const WATCH = { mil: ['hex', '군용기'], sanctioned: ['id', '제재·감시 대상'], conflict: ['link', '충돌·시위'], quakes: ['link', '지진'], gdacs: ['link', '재난 경보'], eonet: ['link', '자연재해'], launches: ['name', '발사'] };
    const seen = {}, primed = {};
    const far = (a, b) => { const p = Math.PI / 180, h = Math.sin((b[1] - a[1]) * p / 2) ** 2 + Math.cos(a[1] * p) * Math.cos(b[1] * p) * Math.sin((b[0] - a[0]) * p / 2) ** 2; return 12742 * Math.asin(Math.sqrt(h)); };  // 두 점 사이 (km)
    function drawZones() {
        if (!booted) return;
        map.getSource('at-zones').setData({ type: 'FeatureCollection', features: state.zones.map((z) => { const ring = []; for (let i = 0; i <= 72; i++) { const a = Math.PI * i / 36, lat = z.lat + z.km / 111.2 * Math.cos(a); ring.push([z.lon + z.km / 111.2 * Math.sin(a) / Math.max(0.1, Math.cos(lat * Math.PI / 180)), lat]); }
            return { type: 'Feature', properties: { name: `${z.name} · ${z.km}km` }, geometry: { type: 'Polygon', coordinates: [ring] } }; }) });
    }
    function addZone(at, name, km) {
        state.zones.push({ id: Date.now().toString(36), name: name.slice(0, 24), lon: +at[0].toFixed(3), lat: +at[1].toFixed(3), km, all: false }); save(); drawZones();
        try { if (window.Notification && Notification.permission === 'default') Notification.requestPermission(); } catch (e) { /* 알림을 못 쓰는 브라우저 */ }
        say(`관심 구역 "${name}" ${km}km를 만들었습니다. 새로 들어오는 것을 "사건" 탭에 알립니다`); showTab('feed');
    }
    function watch(l, s) {
        if (!state.zones.length || !s.rows || !s.cols) return;
        const w = WATCH[l.id], craft = l.kind === 'flights' ? 'hex' : l.id === 'ships' ? 'mmsi' : null; if (!w && !craft) return;
        const kc = s.cols.indexOf(craft || w[0]), nc = s.cols.indexOf(l.kind === 'flights' || l.id === 'mil' ? 'cs' : 'name'), mc = s.cols.indexOf('mil'), sc = s.cols.indexOf('sanc');
        state.zones.forEach((z) => {
            const first = !primed[z.id + l.id]; primed[z.id + l.id] = true;  // 처음 받은 것은 이미 안에 있던 것이라 알리지 않는다
            s.rows.forEach((r) => {
                const special = (mc >= 0 && r[mc]) ? '군용기' : (sc >= 0 && r[sc]) ? '제재·감시 대상' : '';
                if (craft && !z.all && !special) return;
                if (Math.abs(r[1] - z.lat) > z.km / 100 || far([z.lon, z.lat], r) > z.km) return;
                const key = `${z.id}:${l.id}:${r[kc]}`; if (seen[key]) return; seen[key] = 1;
                if (!first) alarm(z, `${special || (w ? w[1] : l.name)} · ${r[nc] || r[kc]}`, r);
            });
        });
        if (Object.keys(seen).length > 60000) Object.keys(seen).forEach((k) => delete seen[k]);
    }
    function alarm(z, text, r) {
        state.alerts.unshift({ t: Math.floor(Date.now() / 1000), zone: z.name, text, lon: r[0], lat: r[1] }); state.alerts = state.alerts.slice(0, 120); save();
        say(`[${z.name}] ${text}`);
        try { if (window.Notification && Notification.permission === 'granted') new Notification(`관제 · ${z.name}`, { body: text }); } catch (e) { /* 알림을 못 쓰는 브라우저 */ }
        if (tab === 'feed') renderSide();
    }
    function go(h) { el('at-found').hidden = true; map.flyTo({ center: [h.lon, h.lat], zoom: Math.max(map.getZoom(), h.zoom || 9) }); if (h.l) pick({ l: h.l, q: h.q, at: [h.lon, h.lat] }); }
    async function search(text) {
        if (text.length < 2) return;
        const hits = [], low = text.toLowerCase(), box = el('at-found');
        conf.layers.forEach((l) => { const s = live[l.id]; if (!s || !s.rows || !s.cols || hits.length > 12) return; ['name', 'cs', 'iata', 'reg'].forEach((c) => { const k = s.cols.indexOf(c); if (k < 0) return;
            s.rows.forEach((r) => { if (hits.length <= 12 && r[k] && String(r[k]).toLowerCase().includes(low)) hits.push({ name: String(r[k]), note: l.name, lon: r[0], lat: r[1], l, q: Object.fromEntries(s.cols.map((n, i) => [n, r[i]])) }); }); }); });
        box.hidden = false; box.innerHTML = '<div class="dim">찾는 중...</div>';
        try { (await getJSON(API + 'live/search?q=' + encodeURIComponent(text))).rows.forEach((r) => hits.push({ name: r.name, note: r.note, lon: r.lon, lat: r.lat, zoom: /country|state/.test(r.kind) ? 5 : 10 })); } catch (e) { /* 지명 찾기가 안 되면 화면에 있는 것만 */ }
        search.hits = hits;
        box.innerHTML = hits.map((h, i) => `<div data-i="${i}"><b>${esc(h.name)}</b> <span class="dim">${esc(h.note || '')}</span></div>`).join('') || '<div class="dim">찾은 것이 없습니다</div>';
    }

    // ---------------------------------------------------------------- 오른쪽: 상세 · 사건 · 화제 · 생방송
    function showTab(t) { tab = t; el('at-tabs').querySelectorAll('.chip').forEach((b) => b.classList.toggle('on', b.dataset.tab === t)); el('at-side-title').textContent = TABS.find((x) => x[0] === t)[1]; renderSide(); }
    const facts = (l, q) => (l.fields || []).map(([name, prop, unit]) => `<div class="at-kv"><span>${esc(name)}</span><b>${esc(fmt(q[prop], unit))}</b></div>`).join('');
    const newsRows = (list) => list.map((a) => `<a class="at-news" href="${esc(a.link || '#')}" target="_blank" rel="noopener"><span class="t">${esc(a.title || a.name || '')}</span><span class="dim">${esc(a.src || '')}${a.ts ? ' · ' + ago(a.ts) : ''}</span></a>`).join('');
    function renderSide() {
        const box = el('at-side'); if (!box || !conf) return;
        if (tab === 'feed') return renderFeed(box);
        if (tab === 'buzz') return renderBuzz(box);
        if (tab === 'tv') return renderTv(box);
        if (!picked) { box.innerHTML = '<div class="empty">지도에서 대상을 누르면 여기에 자세한 내용이 나옵니다.<br><br>빈 곳을 마우스 오른쪽 단추로 누르면 그 지점의 날씨와 나라 정보를 봅니다.<br><br>왼쪽에서 레이어를 켜고 끕니다. 이름에 마우스를 올리면 설명이 나옵니다.</div>'; return; }
        const { l, q, at } = picked, title = String(q[l.title || 'name'] || q.cs || l.name), link = l.link && q[l.link];
        box.innerHTML = `<div class="at-head"><b>${esc(title)}</b><span class="dim">${esc(l.name)} · ${at[1].toFixed(3)}, ${at[0].toFixed(3)}</span></div><div id="at-facts">${facts(l, q)}</div>`
            + `<div class="at-acts">${link ? `<a class="chip" href="${esc(link)}" target="_blank" rel="noopener">원문 열기 ↗</a>` : ''}<button type="button" class="chip" data-a="zoom">가까이</button>`
            + `${l.kind === 'flights' || l.id === 'mil' || l.id === 'ships' || l.kind === 'sats' ? `<button type="button" class="chip${picked.follow ? ' on' : ''}" data-a="follow">따라가기</button>` : ''}<button type="button" class="chip" data-a="weather">이곳 날씨</button><button type="button" class="chip" data-a="close">닫기</button></div><div class="at-acts"><span class="dim">여기에 관심 구역</span>${[50, 200, 500].map((k) => `<button type="button" class="chip" data-a="zone" data-km="${k}">${k}km</button>`).join('')}</div><div id="at-extra"></div>`;
        const extra = el('at-extra');
        if (l.action === 'cam') camera(extra, q);
        else if (l.action === 'incident') incident(extra, q);
        else if (l.action === 'flight') flight(extra, q);
        else if (l.action === 'ship') ship(extra, q);
        else if (l.action === 'person') person(extra, q);
        else if (l.action === 'country' && q.iso) country(extra, q.iso);
        else if (l.action === 'news') { const s = live[l.id]; if (s && s.rows) { const k = s.cols.indexOf('place'); extra.innerHTML = `<h4>${esc(q.place || '')}을(를) 가리키는 다른 뉴스</h4>` + newsRows(s.rows.filter((r) => r[k] === q.place).sort((a, b) => b[4] - a[4]).slice(0, 40).map((r) => ({ title: r[2], link: r[5], src: r[7], ts: r[4] }))); } }
        else if (l.kind === 'sats') { picked.lines = orbit(l, q.norad); ring(picked.lines); extra.innerHTML = `<div class="dim">점선은 앞으로 한 바퀴(${q.period}분) 동안 지나갈 땅 위의 길입니다.</div><div class="at-acts"><a class="chip" href="https://www.n2yo.com/satellite/?s=${esc(String(q.norad))}" target="_blank" rel="noopener">N2YO에서 보기 ↗</a></div>`; }
    }
    // 한국 도로의 사고·공사 지점: 둘레의 CCTV(국가교통정보센터, 같은 열쇠)를 찾아 가까운 순으로 늘어놓고 가장 가까운 것을 바로 튼다
    async function incident(box, q) {
        const mine = picked, [lon, lat] = mine.at, d = 0.2;
        box.innerHTML = '<div class="dim">가까운 CCTV를 찾는 중...</div>';
        let cams = [];
        try {
            const body = await getJSON(`${API}live/cams_kr?w=${(lon - d).toFixed(2)}&s=${(lat - d).toFixed(2)}&e=${(lon + d).toFixed(2)}&n=${(lat + d).toFixed(2)}&z=12`);
            const at = (name) => body.cols.indexOf(name), here = new maplibregl.LngLat(lon, lat);
            cams = body.rows.map((r) => ({ lon: r[at('lon')], lat: r[at('lat')], name: r[at('name')], url: r[at('url')], src: r[at('src')], km: here.distanceTo(new maplibregl.LngLat(r[at('lon')], r[at('lat')])) / 1000 }))
                .sort((a, b) => a.km - b.km).slice(0, 6);
        } catch (e) { /* 아래에서 없다고 알린다 */ }
        if (picked !== mine) return;
        if (!cams.length) { box.innerHTML = '<div class="dim">이 지점 둘레 20km 안에 공개된 CCTV가 없거나 지금 받지 못했습니다.</div>'; return; }
        mine.cams = cams;
        box.innerHTML = `<h4>가까운 CCTV <span class="dim">— 가까운 순, 눌러서 바꿔 봅니다</span></h4><div class="at-acts" id="at-inc-cams">${cams.map((c, i) => `<button type="button" class="chip" data-cam="${i}" title="${esc(c.src || '')}">${esc(c.name)} · ${c.km.toFixed(1)}km</button>`).join('')}</div>`
            + `<video id="at-video" controls muted autoplay playsinline></video><div class="dim">영상 주소는 몇 분만 살아 있습니다. 안 나오면 사고 지점을 다시 눌러 주세요. 카메라가 사고 지점을 비추지 않을 수도 있습니다.</div>`;
        playCam(0);
    }
    function playCam(i) {
        const mine = picked, cam = mine && mine.cams && mine.cams[i], v = el('at-video');
        if (!cam || !v) return;
        if (hls) { hls.destroy(); hls = null; }
        document.querySelectorAll('#at-inc-cams .chip').forEach((b) => b.classList.toggle('on', Number(b.dataset.cam) === i));
        ring([[mine.at, [cam.lon, cam.lat]]]);  // 사고 지점에서 그 카메라까지 선을 긋는다
        if (v.canPlayType('application/vnd.apple.mpegurl')) v.src = cam.url;
        else script(LIB.hls).then(() => { if (picked !== mine || !window.Hls || !Hls.isSupported()) return; hls = new Hls(); hls.loadSource(cam.url); hls.attachMedia(v); }).catch(() => {});
    }
    // ---------------------------------------------------------------- 사고 자동 순회 (고를 수 있다: 위쪽 도구 줄의 '사고 자동 순회' 단추, 고른 것은 기억한다)
    // 켜 두면 '교통사고 (한국 도로)' 레이어의 사고를 새것부터 차례로 30초씩 보여 준다: 그 지점으로 날아가 고르고, 고르면 가까운 CCTV가 저절로 틀어진다(incident).
    // 새 사고가 들어오면 차례를 기다리지 않고 바로 그 사고로 간다. 관제 탭을 보고 있을 때만 돈다
    const tour = { at: 0, hold: 0, seen: null, last: '' };
    function setTour(on) {
        state.tour = on; save();
        el('at-tour').classList.toggle('on', on);
        tour.at = 0; tour.hold = 0; tour.seen = null;
        if (!on) return say('사고 자동 순회를 껐습니다');
        const l = layer('incidents_kr');
        if (l && !state.on[l.id]) { turn(l, true); renderLayers(); }  // 순회할 레이어가 꺼져 있으면 켠다
        say('사고 자동 순회를 켰습니다 · 30초마다 다음 사고로');
    }
    function tourTick() {
        if (!state.tour || state.region === 'jp' || !map || !conf || !visible() || Date.now() < tour.hold) return;
        const l = layer('incidents_kr'), s = live.incidents_kr, now = Date.now();
        if (!l || !s || !s.rows || !s.cols) return;
        if (!s.rows.length) { if (now - tour.at > 30000) { tour.at = now; say('지금 처리 중인 교통사고가 없습니다'); } return; }
        const t = s.cols.indexOf('ts'), keys = s.rows.map((r) => `${r[0]},${r[1]},${r[t]}`);  // 사고 하나를 가리키는 표시: 자리와 발생 시각
        let i = tour.seen ? keys.findIndex((k) => !tour.seen.has(k)) : -1;  // 지난번에 없던 사고가 있으면 그것부터
        const fresh = i >= 0;
        tour.seen = new Set(keys);
        if (!fresh) { if (now - tour.at < 30000) return; i = (keys.indexOf(tour.last) + 1) % keys.length; }
        tour.at = now; tour.last = keys[i];
        const r = s.rows[i];
        go({ lon: r[0], lat: r[1], zoom: 12, l, q: Object.fromEntries(s.cols.map((n, k) => [n, r[k]])) });
        say(fresh ? '새 사고가 들어왔습니다' : `사고 ${i + 1} / ${keys.length}`);
    }
    function sideClick(ev) {
        tour.hold = Date.now() + 60000;  // 옆 칸을 누르는 동안에는 순회를 멈춘다
        const a = ev.target.dataset.a;
        const camBtn = ev.target.closest('[data-cam]'); if (camBtn) return playCam(Number(camBtn.dataset.cam));
        if (a === 'close') return pick(null);
        if (a === 'zoom' && picked) return map.flyTo({ center: picked.at, zoom: Math.max(map.getZoom() + 2, 9) });
        if (a === 'follow' && picked) { picked.follow = !picked.follow; ev.target.classList.toggle('on', picked.follow); if (picked.follow) map.easeTo({ center: picked.at }); return; }
        if (a === 'weather' && picked) return weather(picked.at, ev.target);
        if (a === 'country') return openCountry(ev.target.dataset.iso);
        if (a === 'zone' && picked) return addZone(picked.at, String(picked.q[picked.l.title || 'name'] || picked.q.cs || '관심 구역'), Number(ev.target.dataset.km));
        if (a === 'zone-del') { state.zones = state.zones.filter((z) => z.id !== ev.target.dataset.id); save(); drawZones(); return renderSide(); }
        if (a === 'zone-all') { const z = state.zones.find((x) => x.id === ev.target.dataset.id); if (z) { z.all = !z.all; save(); renderSide(); } return; }
        if (a === 'alerts-clear') { state.alerts = []; save(); return renderSide(); }
        const old = ev.target.closest('[data-past]'); if (old) return pastTrack(old);
        const jump = ev.target.closest('[data-jump]'); if (jump) { const [lon, lat] = jump.dataset.jump.split(',').map(Number); return map.flyTo({ center: [lon, lat], zoom: Math.max(map.getZoom(), 7) }); }
        const row = ev.target.closest('[data-feed]'); if (row) { const [id, i] = row.dataset.feed.split(':'), l = layer(id), s = live[id]; if (s && s.rows[i]) go({ lon: s.rows[i][0], lat: s.rows[i][1], zoom: 6, l, q: Object.fromEntries(s.cols.map((n, k) => [n, s.rows[i][k]])) }); return; }
        const ch = ev.target.dataset.channel; if (ch) { renderTv.now = ch; renderTv(el('at-side')); }
    }
    const WX = { 0: '맑음', 1: '대체로 맑음', 2: '구름 조금', 3: '흐림', 45: '안개', 48: '안개', 51: '이슬비', 53: '이슬비', 55: '이슬비', 61: '비', 63: '비', 65: '강한 비', 71: '눈', 73: '눈', 75: '강한 눈', 80: '소나기', 81: '소나기', 82: '강한 소나기', 95: '뇌우', 96: '뇌우', 99: '뇌우' };
    async function weather(at, btn) { btn.textContent = '받는 중'; try { const w = await getJSON(`${API}live/weather?lat=${at[1].toFixed(2)}&lon=${at[0].toFixed(2)}`); btn.textContent = `${WX[w.weather_code] || '–'} ${w.temperature_2m}°C · 바람 ${w.wind_speed_10m}km/h · 구름 ${w.cloud_cover}%`; } catch (e) { btn.textContent = '날씨를 받지 못함'; } }
    function camera(box, q) {
        const direct = /^https:/.test(q.url), via = API + 'cam?u=' + encodeURIComponent(q.url);
        if (q.kind === 'hls') {
            box.innerHTML = `<video id="at-video" controls muted autoplay playsinline></video><div class="dim">영상이 안 나오면 그 기관이 다른 사이트에서의 재생을 막은 것입니다.</div><div class="at-acts"><a class="chip" href="${esc(q.url)}" target="_blank" rel="noopener">영상 주소 열기 ↗</a></div>`;
            const v = el('at-video');
            if (v.canPlayType('application/vnd.apple.mpegurl')) v.src = q.url;
            else script(LIB.hls).then(() => { if (!picked || picked.q !== q || !window.Hls || !Hls.isSupported()) return; hls = new Hls(); hls.loadSource(q.url); hls.attachMedia(v); }).catch(() => {});
            return;
        }
        box.innerHTML = `<img id="at-cam" alt="" referrerpolicy="no-referrer"><div class="dim" id="at-cam-note">15초마다 새 그림을 받습니다.</div><div class="at-acts"><a class="chip" href="${esc(q.page || q.url)}" target="_blank" rel="noopener">원본 열기 ↗</a></div>`;
        const img = el('at-cam'); let proxied = !direct;
        const load = () => { if (!document.body.contains(img)) return clearInterval(timer); img.src = (proxied ? via : q.url) + (proxied ? '&' : q.url.includes('?') ? '&' : '?') + 't=' + Math.floor(Date.now() / 15000); };
        img.onerror = () => { if (!proxied) { proxied = true; load(); } else el('at-cam-note').textContent = '지금은 그림을 받을 수 없습니다 (카메라가 꺼져 있거나 주소가 바뀜).'; };
        const timer = setInterval(() => { if (visible()) load(); }, 15000); load();
    }
    let airports = null;  // ICAO 부호 -> 공항 이름 (지난 비행 목록에 쓴다)
    async function airportName(code) {
        if (!code) return '?';
        try { if (!airports) { const body = await (sets['set/airports'] = sets['set/airports'] || getJSON(API + 'set/airports')), k = body.cols.indexOf('icao'), i = body.cols.indexOf('iata'), c = body.cols.indexOf('city'); airports = {}; body.rows.forEach((r) => { airports[r[k]] = `${r[i] || r[k]} ${r[c] || ''}`.trim(); }); } } catch (e) { airports = airports || {}; }
        return airports[code] || code;
    }
    async function flight(box, q) {
        box.innerHTML = '<div class="dim">운항 정보를 찾는 중...</div>';
        try {
            const d = await getJSON(`${API}live/flight?hex=${encodeURIComponent(q.hex || '')}&cs=${encodeURIComponent(q.cs || '')}`), r = d.route, p = d.plane, x = d.detail || {};
            if (!picked || picked.q !== q) return;
            const port = (a) => (a && a.iata_code ? `${esc(a.iata_code)} <span class="dim">${esc(a.municipality || a.name || '')}</span>` : '–'), kv = (name, v) => (v ? `<div class="at-kv"><span>${name}</span><b>${esc(String(v))}</b></div>` : '');
            const shots = (d.photos || []).length ? d.photos : p && p.url_photo_thumbnail ? [{ img: p.url_photo_thumbnail, link: p.url_photo }] : [];
            const past = d.past || {}, names = await Promise.all((past.flights || []).map((f) => Promise.all([airportName(f.from), airportName(f.to)])));
            if (!picked || picked.q !== q) return;
            const hm = (sec) => `${Math.floor(sec / 3600)}시간 ${Math.round(sec % 3600 / 60)}분`, day = (ts) => new Date(ts * 1000).toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
            box.innerHTML = (r ? `<div class="at-route">${port(r.from)} <span class="dim">→</span> ${port(r.to)}</div>${kv('항공사', r.airline)}` : '<div class="dim">이 편명의 운항 구간은 공개 자료에 없습니다.</div>')
                + kv('기체', [x.maker || (p && p.manufacturer), x.type || (p && p.type)].filter(Boolean).join(' ')) + kv('기종 부호', x.code || (p && p.icao_type)) + kv('등록', x.reg || (p && p.registration)) + kv('운항사 부호', x.operator) + kv('등록국', p && p.registered_owner_country_name)
                + (shots.length ? `<div class="at-shots">${shots.map((ph) => `<a href="${esc(ph.link || ph.img)}" target="_blank" rel="noopener" title="${esc(ph.by ? '사진: ' + ph.by : '')}"><img src="${esc(ph.img)}" alt="" referrerpolicy="no-referrer" loading="lazy"></a>`).join('')}</div><div class="dim">사진 출처 airport-data.com · 누르면 원본</div>` : '')
                + `<h4>지난 비행</h4>` + ((past.flights || []).length ? past.flights.map((f, i) => `<div class="at-feed" data-past="${f.start + 120}"><span class="tag" style="color:#00bfff">${esc(day(f.start))}</span><span class="t">${esc(f.from ? names[i][0] : '(수신 범위 밖에서 시작)')} → ${esc(f.now ? '비행 중' : f.to ? names[i][1] : '(수신 범위 밖에서 끝)')}${f.cs ? ' · ' + esc(f.cs) : ''}</span><span class="dim">${hm(f.end - f.start)}</span></div>`).join('') + '<div class="dim">누르면 그 비행의 길을 지도에 그립니다. adsb.lol의 공개 항적 기록(최근 엿새)이고, 수신소가 없는 바다 위 구간은 끊겨 보일 수 있습니다.</div>'
                    : '<div class="dim">최근 엿새 동안의 기록이 없습니다.</div>');
            picked.lines = []; if (d.track && d.track.length > 1) picked.lines.push(d.track);  // 이번 비행에서 지나온 길
            if (r && r.to && r.to.longitude != null) picked.lines.push([picked.at, [r.to.longitude, r.to.latitude]]);  // 목적지까지
            ring(picked.lines.concat([picked.trail]));
        } catch (e) { box.innerHTML = '<div class="dim">운항 정보를 받지 못했습니다.</div>'; }
    }
    async function pastTrack(row) {  // 지난 비행 하나의 길을 받아 그린다
        if (!picked || !picked.q.hex) return;
        const q = picked.q; say('지난 비행의 길을 받는 중...');
        try {
            const d = await getJSON(`${API}live/track?hex=${encodeURIComponent(q.hex)}&time=${row.dataset.past}`);
            if (!picked || picked.q !== q) return;
            if (!d.track || d.track.length < 2) return say('그 비행의 길은 기록에 없습니다');
            picked.lines = [d.track]; ring(picked.lines.concat([picked.trail]));
            const lons = d.track.map((c) => c[0]), lats = d.track.map((c) => c[1]);
            map.fitBounds([[Math.min(...lons), Math.min(...lats)], [Math.max(...lons), Math.max(...lats)]], { padding: 60, maxZoom: 8 });
            row.parentNode.querySelectorAll('[data-past]').forEach((n) => n.classList.toggle('on', n === row)); say('');
        } catch (e) { say('그 비행의 길을 받지 못했습니다'); }
    }
    async function ship(box, q) {
        try {
            const d = await getJSON(API + 'live/ship?mmsi=' + encodeURIComponent(q.mmsi));
            if (!picked || picked.q !== q) return;
            const kv = (name, v) => (v ? `<div class="at-kv"><span>${name}</span><b>${esc(String(v))}</b></div>` : '');
            box.innerHTML = (d.listed ? `<div class="at-kv"><span>감시 목록</span><b class="lv4">${esc(d.listed.risk)}</b></div><div class="at-acts"><a class="chip" href="${esc(d.listed.link)}" target="_blank" rel="noopener">목록에서 보기 ↗</a></div>` : '')
                + kv('IMO 번호', d.imo) + kv('호출부호', d.call) + kv('크기', d.length ? `${d.length} × ${d.beam} m` : '') + kv('흘수', d.draught ? d.draught + ' m' : '')
                + (d.trail && d.trail.length > 1 ? `<div class="dim">점선은 받아 둔 지난 ${Math.round(d.trail.length * 2)}분 안팎의 길입니다.</div>` : d.name === undefined ? '<div class="dim">현재 수신한 선박 상세 정보가 없습니다.</div>' : '')
                + `<div class="at-acts"><a class="chip" href="https://www.vesselfinder.com/?mmsi=${encodeURIComponent(q.mmsi)}" target="_blank" rel="noopener">VesselFinder에서 보기 ↗</a></div>`;
            if (d.trail && d.trail.length > 1) { picked.lines = [d.trail]; ring(picked.lines.concat([picked.trail])); }
        } catch (e) { box.innerHTML = ''; }
    }
    const photo = (url) => (url ? `<img class="at-photo" src="${esc(url.replace(/^http:/, 'https:'))}?width=220" alt="" referrerpolicy="no-referrer">` : '');
    async function person(box, q) {
        box.innerHTML = `${photo(q.img)}<div class="at-acts"><button type="button" class="chip" data-a="country" data-iso="${esc(q.iso)}">${esc(q.country)} 전체 보기</button></div><div class="dim">관련 뉴스를 찾는 중...</div>`;
        try {
            const d = await getJSON(`${API}live/person?name=${encodeURIComponent(q.name)}&en=${encodeURIComponent(q.en || '')}`);
            if (!picked || picked.q !== q) return;
            box.innerHTML = `${photo(q.img)}<div class="at-acts"><button type="button" class="chip" data-a="country" data-iso="${esc(q.iso)}">${esc(q.country)} 전체 보기</button></div>`
                + (d.mine.length ? `<h4>터미널이 모은 뉴스 ${d.mine.length}건</h4>${newsRows(d.mine)}` : '') + `<h4>국내 언론 (최근 3일)</h4>${newsRows(d.home) || '<div class="dim">없음</div>'}<h4>해외 언론 (최근 3일)</h4>${newsRows(d.world) || '<div class="dim">없음</div>'}<div class="dim">직책과 사진은 Wikidata 기준이라 바뀐 직후에는 늦을 수 있습니다. 뉴스는 구글 뉴스 검색.</div>`;
        } catch (e) { box.innerHTML = '<div class="dim">뉴스를 받지 못했습니다.</div>'; }
    }
    async function country(box, iso) {
        box.innerHTML = '<div class="dim">나라 정보를 모으는 중...</div>';
        try {
            const d = await getJSON(API + 'live/country?iso=' + encodeURIComponent(iso)), adv = d.advisory;
            box.innerHTML = `<h4>${esc(d.name)} <span class="dim">수도 ${esc(d.capital || '–')} · 인구 ${(d.pop / 1e6).toFixed(1)}백만</span></h4>`
                + (adv ? `<div class="at-kv"><span>여행경보 (미 국무부)</span><b class="lv${adv.level}">${adv.level}단계</b></div>` : '')
                + (d.stats && d.stats.length ? d.stats.map((x) => `<div class="at-kv"><span>${esc(x.name)} <i class="dim">${esc(x.year)}</i></span><b>${x.unit === 'usd' ? (x.value >= 1e12 ? (x.value / 1e12).toFixed(2) + '조 달러' : x.value >= 1e8 ? Math.round(x.value / 1e8).toLocaleString('en-US') + '억 달러' : Math.round(x.value).toLocaleString('en-US') + ' 달러') : x.value.toFixed(1) + '%'}</b></div>`).join('') : '')
                + d.people.map((p) => `<div class="at-kv"><span>${esc(p.role)}</span><b>${esc(p.name)}</b></div>`).join('')
                + (d.trends.length ? `<h4>지금 인기 검색어</h4>${d.trends.slice(0, 12).map((t) => `<a class="at-news" href="${esc(t.link || '#')}" target="_blank" rel="noopener"><span class="t"><b>${esc(t.term)}</b> <span class="dim">${esc(t.traffic || '')}</span></span><span class="dim">${esc(t.news || '')}</span></a>`).join('')}` : '')
                + (d.wiki.length ? `<h4>많이 본 위키 문서 (그제)</h4><div class="at-tags">${d.wiki.slice(0, 12).map((w) => `<a href="https://${esc(w.project)}.org/wiki/${encodeURIComponent(w.title.replace(/ /g, '_'))}" target="_blank" rel="noopener">${esc(w.title)}</a>`).join('')}</div>` : '')
                + `<h4>이 나라를 가리키는 뉴스 ${d.news.length}건</h4>${newsRows(d.news) || '<div class="dim">없음</div>'}`;
        } catch (e) { box.innerHTML = '<div class="dim">나라 정보를 받지 못했습니다.</div>'; }
    }
    function openCountry(iso, at) { const l = { id: '_land', name: '나라', action: 'country', fields: [] }; picked = { l, q: { name: iso, iso }, at: at || (picked ? picked.at : [0, 0]), trail: [] }; showTab('detail'); }
    async function spot(at) {  // 빈 곳을 오른쪽 단추로: 그 지점이 속한 나라
        if (!map.getSource('at-lands')) map.addSource('at-lands', { type: 'geojson', data: await (sets.lands = sets.lands || getJSON(API + 'set/countries_poly')) });
        if (!map.getLayer('at-lands-hit')) { map.addLayer({ id: 'at-lands-hit', type: 'fill', source: 'at-lands', paint: { 'fill-opacity': 0 } }, 'z-fill'); await new Promise((r) => { map.once('idle', r); setTimeout(r, 1500); }); }
        const f = map.queryRenderedFeatures(map.project(at), { layers: ['at-lands-hit'] })[0];
        picked = { l: { id: '_spot', name: f ? f.properties.ko : '바다 또는 경계 밖', action: f ? 'country' : '', fields: [] }, q: { name: f ? f.properties.ko : '이 지점', iso: f ? f.properties.iso : '' }, at: [at.lng, at.lat], trail: [] };
        ring(); showTab('detail');
    }
    function listNews(l, items, at) {
        picked = { l: { id: '_list', name: l.name, fields: [] }, q: { name: `${items[0] ? items[0].place : ''} 둘레의 뉴스 ${items.length}건` }, at, trail: [] }; ring(); renderSide();
        el('at-extra').innerHTML = newsRows(items.sort((a, b) => b.ts - a.ts).map((p) => ({ title: `[${p.place}] ${p.name}`, link: p.link, src: p.src, ts: p.ts })));
    }
    function renderFeed(box) {
        const zones = state.zones.map((z) => `<div class="at-feed"><span class="tag" style="color:#ffb000">구역</span><span class="t" data-jump="${z.lon},${z.lat}">${esc(z.name)} · ${z.km}km</span>`
            + `<button type="button" class="chip${z.all ? ' on' : ''}" data-a="zone-all" data-id="${z.id}" title="켜면 모든 항공기와 배가 들어올 때도 알린다 (끄면 군용기·감시 대상·사건만)">전부</button><button type="button" class="chip" data-a="zone-del" data-id="${z.id}">지우기</button></div>`).join('');
        const alerts = state.alerts.map((a) => `<div class="at-feed" data-jump="${a.lon},${a.lat}"><span class="tag" style="color:#ff4444">${esc(a.zone)}</span><span class="t">${esc(a.text)}</span><span class="dim">${ago(a.t)}</span></div>`).join('');
        const head = `<h4>관심 구역 ${state.zones.length}곳 <span class="dim">— 지도에서 대상을 누르거나 빈 곳을 오른쪽 단추로 누른 뒤 "여기에 관심 구역"</span></h4>${zones}`
            + (state.alerts.length ? `<h4>알림 ${state.alerts.length}건 <button type="button" class="chip" data-a="alerts-clear">비우기</button></h4>${alerts}` : '') + '<h4>사건 (가까운 시각 순)</h4>';
        const rows = [];
        conf.layers.filter((l) => l.feed && state.on[l.id] && live[l.id] && live[l.id].rows).forEach((l) => { const s = live[l.id], t = s.cols.indexOf('ts'), n = s.cols.indexOf('name'), k = s.cols.indexOf('kind'); s.rows.forEach((r, i) => rows.push({ l, i, ts: r[t], name: r[n], kind: k >= 0 ? r[k] : '' })); });
        const now = Date.now() / 1000; rows.sort((a, b) => Math.abs(now - a.ts) - Math.abs(now - b.ts));
        box.innerHTML = head + rows.slice(0, 200).map((r) => `<div class="at-feed" data-feed="${r.l.id}:${r.i}"><span class="tag" style="color:${r.l.color || (r.l.colorBy && (r.l.colorBy.map[r.kind] || r.l.colorBy.other)) || '#aaa'}">${esc(r.kind || r.l.name)}</span><span class="t">${esc(r.name || '')}</span><span class="dim">${ago(r.ts)}</span></div>`).join('')
            || head + '<div class="empty">켜 놓은 사건 레이어가 없거나 아직 받는 중입니다.<br>왼쪽의 "분쟁·사건", "재난·환경"에서 레이어를 켜면 여기에 가까운 시각 순으로 모입니다.</div>';
    }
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
