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
