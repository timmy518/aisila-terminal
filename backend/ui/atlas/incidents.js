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
