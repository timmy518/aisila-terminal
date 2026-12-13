    function renderView(box) {
        const v = ws.view, has = seriesItems(), opt = (cur) => `<option value="">–</option>` + varOptions(cur), what = `<select data-vw="what"><option value="value"${v.what === 'value' ? ' selected' : ''}>값</option><option value="ret"${v.what === 'ret' ? ' selected' : ''}>수익률 %</option></select>`;
        if (!v.x && has.length) v.x = has[0].var; if (!v.y && has.length > 1) v.y = has[1].var;
        let form = '';
        if (v.kind === 'scatter') form = `<div class="row"><label>가로 자료</label><select data-vw="x">${opt(v.x)}</select></div><div class="row"><label>세로 자료</label><select data-vw="y">${opt(v.y)}</select></div><div class="row"><label>무엇으로</label>${what}</div><div class="desc">같은 날짜의 두 값을 점으로 찍고 회귀선을 긋습니다. 상관·기울기·결정계수는 아래 표에.</div>`;
        else if (v.kind === 'hist') form = `<div class="row"><label>자료</label><select data-vw="x">${opt(v.x)}</select></div><div class="row"><label>무엇으로</label>${what}</div><div class="row"><label>칸 수</label><input type="number" data-vw="bins" value="${v.bins}" min="5" max="200"></div><div class="desc">값(또는 수익률)의 히스토그램. 평균·표준편차·왜도·첨도·분위수는 아래 표에.</div>`;
        else if (v.kind === 'curve') form = `<div class="row"><label>만기</label><input type="text" data-vw="curve" value="${esc(v.curve)}" placeholder="A=0.25, B=2, C=10, D=30" style="flex:1"></div><div class="row"><label>시점</label><input type="text" data-vw="dates" value="${esc(v.dates)}" placeholder="비우면 최근·1달·3달·1년 전" style="flex:1"></div><div class="desc">금리 자료마다 만기(년)를 적으면 그 시점의 곡선을 겹쳐 그립니다. 시점은 2026-10-10처럼 쉼표로 여러 개.</div>`;
        else form = `<div class="row"><label>자료들</label><input type="text" data-vw="vars" value="${esc(v.vars || has.map((it) => it.var).join(', '))}" placeholder="A, B, C" style="flex:1"></div><div class="row"><label>무엇으로</label>${what}</div><div class="desc">자료들 사이의 상관계수 표를 차트 아래에 그립니다 (차트는 그대로).</div>`;
        box.innerHTML = `<div class="lab-form"><div class="desc">자료를 다른 모양으로 봅니다. 켜면 차트가 그 보기로 바뀌고, 끄면 원래 차트로 돌아옵니다.</div>`
            + `<div class="row"><label></label><label style="width:auto"><input type="checkbox" data-vw="on" ${v.on ? 'checked' : ''}> 보기 켜기</label></div>`
            + `<div class="lab-bar" style="border:0;padding:0">${VIEWS.map(([k, name]) => `<button type="button" class="chip${v.kind === k ? ' on' : ''}" data-view="${k}">${name}</button>`).join('')}</div>${form}</div>`;
    }
    function onViewInput(ev) {
        const t = ev.target, v = ws.view;
        if (t.dataset.vw) { const k = t.dataset.vw; v[k] = t.type === 'checkbox' ? t.checked : t.type === 'number' ? Number(t.value) : t.value; if (k === 'on') refresh(); else { compute(); redraw(); renderResults(); renderBar(); save(); } }
    }
