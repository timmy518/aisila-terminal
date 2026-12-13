
    // 공포·탐욕의 한 묶음: 머리줄에 그 지수의 종합 점수, 그 아래 들여 쓴 줄들이 그 지수의 세부 항목. 미국 화면(주식)과 크립토 화면이 같이 쓴다
    function fgGroup(name, source, v, parts, why) {
        const word = (x) => `${x.score} ${FG_KO[x.rating] || esc(x.rating)}`;
        const part = (p) => `<div class="fgp-row" title="${esc(p.note)}"><span>${esc(p.name)}</span><div class="fg-bar"><i style="left:${p.score}%"></i></div><span class="val">${word(p)}</span></div>`;
        return !v ? '' : `<div class="fg-group"><div class="fg-row"><b>${name}</b><div class="fg-bar"><i style="left:${v.score}%"></i></div><span class="val">${word(v)}</span></div>`
            + `<div class="fg-sub"><div class="g-note fg-wide">${source}${v.prev != null ? ` · 전일 ${v.prev} · 1주 전 ${v.week} · 1달 전 ${v.month}` : ''}</div>`
            + `${parts.map(part).join('') || `<div class="g-note fg-wide" style="white-space:normal">${why}</div>`}</div></div>`;
    }

    function renderFearGreed() {
        const fg = macro.feargreed;
        if (!fg || !fg.stock) { $('fg').innerHTML = '<div class="empty">게시본에서는 CNN 주식 공포·탐욕 지수 수집을 중지했습니다.</div>'; return; }
        $('fg').innerHTML = fgGroup('주식', 'CNN · 미국 증시', fg.stock, fg.parts || [], '세부 항목을 받지 못했습니다');  // 크립토 지수는 지역 선택의 크립토 화면에 있다
    }

    const pctCell = (v) => v == null ? '<span class="flat">–</span>' : `<span class="${v > 0 ? 'up' : v < 0 ? 'down' : 'flat'}">${signed(v)}</span>`;
