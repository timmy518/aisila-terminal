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
