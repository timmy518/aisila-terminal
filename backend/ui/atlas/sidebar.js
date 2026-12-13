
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
