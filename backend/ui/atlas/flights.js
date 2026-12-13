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
