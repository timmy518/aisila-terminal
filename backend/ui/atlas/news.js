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
