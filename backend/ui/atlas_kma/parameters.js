    async function show(id) {
        const right = $('#ak-right');
        right.innerHTML = '<div class="empty">받는 중...</div>';
        let it;
        try { it = await getJSON(API + 'item/' + id); } catch (e) { right.innerHTML = '<div class="empty">이 API의 안내를 받지 못했습니다.</div>'; return; }
        cur = it; list();
        const file = it.kind === 'file';
        right.innerHTML = `<div class="ak-head"><b>${esc(it.name)}</b><span class="dim">${esc(it.cat)} · ${esc(it.sub)} · ${esc(it.group)}</span><span class="dim">${esc(it.path)} · 응답: ${KIND[it.kind] || it.kind}</span></div>`
            + `<div class="ak-params">${it.params.map(([name, sample, mean, desc]) => `<label for="ak-p-${esc(name)}">${esc(name)}</label><input type="text" id="ak-p-${esc(name)}" data-p="${esc(name)}" data-had="${sample !== '' ? 1 : 0}" value="${esc(fill(name, sample, mean + ' ' + desc, it.now))}" maxlength="80" autocomplete="off"><span class="dim" title="${esc(mean + (desc ? ' — ' + desc : ''))}">${esc(mean)}${desc ? ' — ' + esc(desc) : ''}</span>`).join('') || '<span class="dim">인자가 없습니다.</span>'}</div>`
            + `<div class="ak-acts">${file ? '' : '<button type="button" class="chip" data-a="call">부르기</button>'}<button type="button" class="chip" data-a="file" title="응답을 파일로 내려받는다 (40MB까지). 수치모델·레이더·위성의 원시 파일은 이것으로 받는다">파일 받기</button><span class="dim">지금 ${esc(it.now.kst)} KST · ${esc(it.now.utc)} UTC · 날짜 꼴 인자는 지금(정시)으로 채워 두었습니다. 빈칸으로 두면 대개 가장 새 자료입니다.</span></div>`
            + (it.outputs.length ? `<div class="ak-outs">응답 항목: ${it.outputs.map(([v, m]) => `<b>${esc(v)}</b> ${esc(m)}`).join(' · ')}</div>` : '')
            + `<div class="ak-out" id="ak-out"><span class="dim">${file ? "파일을 내려받는 API입니다. '파일 받기'를 누르면 받습니다 (받은 크기만큼 하루 용량에서 나갑니다)." : "'부르기'를 누르면 결과가 여기에 나옵니다."}</span></div>`;
    }

    function query() {
        const q = new URLSearchParams();
        box.querySelectorAll('[data-p]').forEach((inp) => { const v = inp.value.trim(); if (v !== '' || inp.dataset.had === '1') q.set(inp.dataset.p, v); });  // 본보기에 있던 인자는 빈칸이어도 보낸다 (빈칸 = 가장 새 자료인 API가 많다)
        return q;
    }
