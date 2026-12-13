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
