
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
