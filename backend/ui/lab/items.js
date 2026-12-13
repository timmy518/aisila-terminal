
    // ---------------------------------------------------------------- 왼쪽: 자료 목록과 자료 고르기
    function renderItems() {
        el('lab-count').textContent = `${ws.items.length}개`;
        // 내 자료 목록(위)과 자료 고르기(아래)를 같이 보인다 (10-28 사용자 "자료칸쪽에 추가랑 목록이 상호간 전환하게끔 되어있는데 둘다 동시에 볼수있게끔해" — 전엔 '＋ 추가'·'← 목록'으로 바꿔 봤다)
        const pending = ws.items.some((x) => x.kind === 'data' && !data.has(x.key) && !failed.has(x.key));
        el('lab-items').innerHTML = ws.items.map((it) => {
            const v = valueOf(it), isS = F.isSeries(v);
            let err = it.kind === 'data' ? failed.get(it.key) : errors.get(it.id);
            if (err && pending && it.kind === 'formula' && /자료가 없습니다/.test(err)) err = '';  // 쓰는 자료가 아직 오는 중이다
            const ctl = isS ? `<div class="ctl"><label><input type="checkbox" data-a="show" ${it.show ? 'checked' : ''}> 보임</label>`
                + `<select data-a="type" title="그리는 모양">${TYPES.map(([id, name]) => `<option value="${id}"${it.type === id ? ' selected' : ''}>${name}</option>`).join('')}</select>`
                + (it.type === 'candle' ? `<select data-a="candle" title="봉 하나가 나타내는 기간">${CANDLES.map(([id, name]) => `<option value="${id}"${(it.candle || '') === id ? ' selected' : ''}>${id ? name : `원래 주기 (${FREQ_NAME[F.freqOf(v)]})`}</option>`).join('')}</select>` : '')
                + `<select data-a="pane" title="어느 칸에 그릴지 (같은 칸이면 겹쳐진다)">${[1, 2, 3, 4].map((n) => `<option value="${n}"${it.pane === n ? ' selected' : ''}>${n}칸</option>`).join('')}</select>`
                + `<select data-a="axis" title="값을 읽는 축 — 단위가 다른 자료도 한 칸에 겹쳐 본다. '새 축'을 고르면 축이 하나 더 생긴다 (몇 개든)">${axisChoices(it).map(([id, name]) => `<option value="${id}"${(it.axis || 'l') === id ? ' selected' : ''}>${name}</option>`).join('')}</select></div>` : '';
            const info = isS ? `<small style="color:var(--text-dim)">${v.t.length ? F.dayText(v.t[0]).slice(0, 7) + '~' : ''}</small>` : typeof v === 'number' ? `<span class="val">${num(v)}</span>` : F.isTable(v) ? '<span class="val">표</span>' : '';
            return `<div class="lab-item${it.show || !isS ? '' : ' off'}" data-id="${it.id}"><div class="top"><button type="button" class="dot" data-a="color" style="background:${it.color}" title="색 바꾸기"></button><span class="var">${esc(it.var)}</span>`
                + `<span class="name" title="${esc(it.kind === 'data' ? it.key : it.expr)}">${esc(it.name)}</span>${info}<button type="button" class="x" data-a="del" title="지우기">✕</button></div>`
                + (it.kind === 'formula' ? `<div class="expr" data-a="edit" title="눌러서 식 고치기">= ${esc(it.expr)}</div>` : '') + ctl
                + (isS && it.type === 'candle' ? `<div class="note">${esc(candleNote(v, it.candle))}</div>` : '')
                + (err ? `<div class="err"${it.kind === 'data' ? ' data-a="retry" style="cursor:pointer"' : ''}>${esc(err)}</div>` : v === undefined ? '<div class="expr">받는 중...</div>' : '') + '</div>';
        }).join('') || '<div class="empty">아직 자료가 없습니다.<br>아래 "자료 추가"에서 지수·금리·환율 같은 자료를 고르세요.<br>고른 자료는 A, B, C… 이름으로 공식에서 부릅니다.</div>';
    }
