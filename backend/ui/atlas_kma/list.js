    function list() {
        if (!items) return;
        const words = pick.q.split(/\s+/).filter(Boolean);
        const rows = items.filter((i) => (!pick.cat || i.cat === pick.cat) && words.every((w) => i.hay.includes(w)));
        $('#ak-count').textContent = `${rows.length}건`;
        let last = '';
        $('#ak-list').innerHTML = rows.map((i) => {
            const head = `${i.cat} · ${i.group}`, h = head !== last ? `<h5>${esc(head)}</h5>` : ''; last = head;
            return `${h}<div class="ak-row${cur && cur.id === i.id ? ' on' : ''}" data-id="${i.id}" title="${esc(i.name)} — ${esc(i.tail)}"><span class="t">${esc(i.name === i.group ? i.tail : i.name)}</span><span class="k">${KIND[i.kind] || i.kind}</span></div>`;
        }).join('') || '<div class="empty">맞는 API가 없습니다.</div>';
    }

    // 본보기 값이 날짜·시각 꼴이면 지금으로 바꿔 채운다 (본보기는 몇 해 전 날짜다). 설명에 UTC라고 적힌 인자는 UTC로. 12자리(년월일시분)는 정시로, 시작 시각(tm1 등)은 한 시간 앞으로
    function fill(name, sample, note, now) {
        const utc = /UTC/i.test(note) && !/KST/i.test(note), base = utc ? now.utc : now.kst;
        const back = (stamp, hours) => { const d = new Date(Date.UTC(+stamp.slice(0, 4), +stamp.slice(4, 6) - 1, +stamp.slice(6, 8), +stamp.slice(8, 10)) - hours * 3600000); return d.toISOString().replace(/[-T:]/g, '').slice(0, 10); };
        const first = /^(tm1|tm_st|start|stm|sdate|tmst)$/i.test(name);
        if (/^(19|20)\d{10}$/.test(sample)) return back(base, first ? 1 : 0) + '00';
        if (/^(19|20)\d{8}$/.test(sample)) return back(base, first ? 1 : 0);
        if (/^(19|20)\d{6}$/.test(sample)) return base.slice(0, 8);
        return sample;
    }

