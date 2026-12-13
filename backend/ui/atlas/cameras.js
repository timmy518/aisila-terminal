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
