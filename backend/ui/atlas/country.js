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
