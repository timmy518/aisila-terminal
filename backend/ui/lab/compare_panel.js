    function renderCompare(box) {
        const c = ws.compare, step = c.unit === 'M' ? 0.5 : 1, reach = Math.max(12, c.before + c.after);
        if (!c.target && seriesItems().length) c.target = seriesItems()[0].var;
        box.innerHTML = `<div class="lab-form"><div class="desc">같은 자료의 서로 다른 시기를 <b>기준일</b>에 맞춰 겹칩니다. 곡선을 좌우로 밀어 보고, 기울기·상관을 비교하고, 한쪽의 날짜를 다른 쪽에 대입합니다.</div>`
            + `<div class="row"><label></label><label style="width:auto"><input type="checkbox" data-c="on" ${c.on ? 'checked' : ''}> 구간 대조 켜기 (차트가 대조 화면으로 바뀝니다)</label></div>`
            + `<div class="row"><label>대상 자료</label><select data-c="target">${varOptions(c.target)}</select></div>`
            + `<div class="row"><label>단위</label><select data-c="unit">${Object.entries(UNITS).map(([k, v]) => `<option value="${k}"${c.unit === k ? ' selected' : ''}>${v}</option>`).join('')}</select><select data-c="how" title="자료가 단위보다 촘촘할 때 모으는 방법">${[['mean', '평균으로'], ['last', '마지막 값으로']].map(([k, v]) => `<option value="${k}"${c.how === k ? ' selected' : ''}>${v}</option>`).join('')}</select></div>`
            + `<div class="row"><label>값</label><select data-c="mode">${MODES.map(([k, v]) => `<option value="${k}"${c.mode === k ? ' selected' : ''}>${v}</option>`).join('')}</select><label style="width:auto" title="0 이하의 값은 그려지지 않는다"><input type="checkbox" data-c="log" ${c.log ? 'checked' : ''}> 로그</label></div>`
            + `<div class="row"><label>기준일 앞·뒤</label><input type="number" data-c="before" value="${c.before}" min="0" title="기준일 앞으로 몇 ${UNITS[c.unit]}"><input type="number" data-c="after" value="${c.after}" min="1" title="기준일 뒤로 몇 ${UNITS[c.unit]}"></div></div>`
            + `<div class="lab-form">` + c.wins.map((w, i) => `<div class="lab-win"><div class="row"><button type="button" class="dot" data-a="win-color" data-i="${i}" style="width:10px;height:10px;border:0;background:${w.color}"></button><input type="text" data-w="name" data-i="${i}" value="${esc(w.name)}" style="flex:1"><button type="button" class="x" data-a="win-del" data-i="${i}" style="background:none;border:0;color:var(--text-dim);cursor:pointer">✕</button></div>`
                + `<div class="row"><label>기준일</label><input type="date" data-w="anchor" data-i="${i}" value="${esc(w.anchor)}"></div>`
                + `<div class="row"><label>이동 <b id="lab-shift-${i}">${Number(w.shift) || 0}</b></label><input type="range" data-w="shift" data-i="${i}" min="${-reach}" max="${reach}" step="${step}" value="${Number(w.shift) || 0}" title="곡선을 좌우로 민다. 음수면 앞당긴다"></div></div>`).join('')
            + `<div class="row"><button type="button" class="act" data-a="win-add">＋ 구간 추가</button>${c.wins.length > 1 ? '<button type="button" class="chip" data-a="best" title="첫 구간과 수준 상관이 가장 높아지는 이동 폭을 찾아 맞춘다 (겹치는 부분이 첫 구간의 2/3 이상인 범위 안에서)">가장 닮는 이동 찾기</button>' : ''}</div></div>`
            + `<div class="lab-form"><div class="desc">날짜 대입: 첫 구간의 날짜를 넣으면, 지금 겹쳐 놓은 상태에서 다른 구간의 어느 날짜에 해당하는지 계산합니다.</div><div class="row"><label>첫 구간의 날짜</label><input type="date" data-c="event" value="${esc(c.event || '')}"></div></div>`;
    }
    function onCompareInput(ev) {
        const t = ev.target, c = ws.compare;
        if (t.dataset.c) { const k = t.dataset.c; c[k] = t.type === 'checkbox' ? t.checked : t.type === 'number' ? Math.max(0, Number(t.value) || 0) : t.value; if (k === 'on' || k === 'unit') { refresh(); } else { compute(); redraw(); renderResults(); renderBar(); save(); } return; }
        if (t.dataset.w) { const w = c.wins[Number(t.dataset.i)]; if (!w) return; w[t.dataset.w] = t.dataset.w === 'shift' ? Number(t.value) : t.value; if (t.dataset.w === 'shift') el(`lab-shift-${t.dataset.i}`).textContent = w.shift; redraw(); renderResults(); save(); }
    }
