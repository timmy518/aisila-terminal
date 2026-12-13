
    // ---------------------------------------------------------------- 왼쪽: 레이어 목록
    // 지도 탭(전세계·대한민국·일본) 밑의 분류 탭 (2026-10-26 사용자 "각 하위탭을 선택했을때 하위의하위탭이 동일하게 각각에 대해 나오게"): 레이어 묶음이 곧 분류. 탭마다 따로 기억한다
    const catList = () => conf.groups.filter((g) => conf.layers.some((l) => l.group === g && allowed(l)));
    function catOf() { const c = (state.cat || {})[state.region] || 'all'; return c === 'all' || catList().includes(c) ? c : 'all'; }
    function renderCats() {
        const box = el('at-cats'); if (!box || !conf) return;
        const cur = catOf(), on = (g) => conf.layers.filter((l) => l.group === g && allowed(l) && (l.kind === 'switch' ? swOn(l) : state.on[l.id])).length;
        box.innerHTML = [['all', '전체']].concat(catList().map((g) => [g, g])).map(([v, name]) => { const n = v === 'all' ? 0 : on(v);
            return `<button type="button" class="chip${v === cur ? ' on' : ''}" data-cat="${esc(v)}" title="${v === 'all' ? '모든 분류의 레이어' : esc(name) + ' 레이어만'}">${esc(name)}${n ? `<span class="n">${n}</span>` : ''}</button>`; }).join('');
        const key = state.region + '|' + cur, act = box.querySelector('.chip.on');  // 좁은 화면(한 줄로 옆으로 밀어 봄): 고른 칸이 바뀌었을 때만 그 칸이 보이게 민다
        if (renderCats.key !== key && act && box.scrollWidth > box.clientWidth) { const a = act.getBoundingClientRect(), b = box.getBoundingClientRect(); if (a.left < b.left || a.right > b.right) box.scrollLeft += a.left - b.left - 8; }
        renderCats.key = key;
    }
    function pickCat(v) { state.cat = state.cat || {}; state.cat[state.region] = v; save(); renderLayers(); }
    function renderLayers() {
        if (!conf) return;
        renderCats();
        const cur = catOf();
        el('at-layers').innerHTML = conf.groups.filter((g) => cur === 'all' || g === cur).map((g) => [g, conf.layers.filter((l) => l.group === g && allowed(l))]).filter(([, list]) => list.length).map(([g, list]) => `<h4>${esc(g)}</h4>` + list.map((l) => {
            const missing = l.need && !conf.keys[l.need], sc = l.colorScale, grad = sc ? `linear-gradient(90deg, ${sc.stops.map((s) => s[1]).join(', ')})` : '';
            const dot = grad || l.color || (l.colorBy ? Object.values(l.colorBy.map)[0] : l.kind === 'flights' ? '#22dd66' : '#888');
            return `<label class="at-row${missing && !l.partial ? ' need' : ''}" title="${esc(l.note || '')}"><input type="checkbox" data-id="${l.id}" ${(l.kind === 'switch' ? swOn(l) : state.on[l.id]) ? 'checked' : ''}><span class="dot" style="background:${dot}"></span><span class="name">${esc(l.name)}</span>`
                + `<span class="n" id="at-n-${l.id}">${missing ? esc(l.partial || '열쇠 필요') : ''}</span></label>`
                + (sc && state.on[l.id] ? `<div class="at-scale" title="색 눈금"><i style="background:${grad}"></i><span>${sc.stops[0][0]}</span><span>${sc.stops[Math.floor(sc.stops.length / 2)][0]}</span><span>${sc.stops[sc.stops.length - 1][0]}${esc(sc.unit || '')}</span></div>` : '');
        }).join('')).join('');
        conf.layers.forEach(renderCount);
        const keys = Object.entries(conf.keys);
        el('at-keys').innerHTML = `<div class="at-keybox" title="무료 열쇠를 발급받아 서버의 data/settings.json에 넣으면 켜진다 (다시 켤 필요 없이 10초 안에 반영)">열쇠 ${keys.filter(([, v]) => v).length}/${keys.length} · `
            + keys.map(([k, v]) => `<span class="${v ? 'ok' : 'no'}" title="${esc(KEY_HELP[k] || '')}에서 발급">${esc(k)}</span>`).join(' ')
            + ` <button type="button" class="at-keyput" data-keyput="1" title="열쇠를 이 화면에서 넣는다 — 서버의 data/settings.json 에 저장되고 넣은 값은 다시 보여 주지 않는다">열쇠 넣기</button>` + `<div id="at-kma-use" title="${esc(kmaUse.tip || '')}">${esc(kmaUse.text || '')}</div><div id="at-its-use" title="${esc(itsUse.tip || '')}">${esc(itsUse.text || '')}</div></div>`;
        el('at-count').textContent = `${conf.layers.filter((l) => state.on[l.id]).length}개 켬`;
    }
