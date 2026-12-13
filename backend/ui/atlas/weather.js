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
