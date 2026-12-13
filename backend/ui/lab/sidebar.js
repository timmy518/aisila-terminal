
    // ---------------------------------------------------------------- 오른쪽: 공식 목록
    function renderSideTabs() { chips('lab-side', SIDES, side, (v) => { side = v; renderSide(); }); }
    const varOptions = (current) => seriesItems().map((it) => `<option value="${esc(it.var)}"${it.var === current ? ' selected' : ''}>${esc(it.var)} ${esc(it.name)}</option>`).join('');
    function userFns() { return ws.fns.map((text) => { try { const d = F.parseDefinition(text); return { id: d.name, ko: d.name, cat: '내 공식', desc: `= ${d.body}`, params: d.params.map((p) => ({ type: 'x', name: p })), user: true }; } catch (e) { return null; } }).filter(Boolean); }
    function renderSide() {
        const box = el('lab-sidebox');
        if (side === 'compare') return renderCompare(box);
        if (side === 'view') return renderView(box);
        if (side === 'mine') return renderMine(box);
        if (side === 'save') return renderSave(box);
        // 공식 목록: 분류는 그대로 두되 한 창에서 스크롤로 전부 본다 (10-28 사용자 "그 분류자체는 좋지만 하나의 창에서 스크롤해서 그냥 볼수있도록해").
        // 위의 분류 단추는 거르지 않고 그 분류 머리로 옮겨 가는 바로가기 (스크롤해도 위에 붙어 있다)
        const all = F.FUNCS.concat(userFns()), cats = [...new Set(all.map((f) => f.cat))], cat = cats.includes(renderSide.cat) ? renderSide.cat : cats[0];
        const has = seriesItems();
        const FIELDS = '#lab-expr, #lab-expr-name, #lab-pick-name, [data-p]', typed = {}, shownFor = renderSide.shown;  // 다시 그려도 적던 내용은 남긴다
        box.querySelectorAll(FIELDS).forEach((n) => { typed[n.id || 'p' + n.dataset.p] = n.value; });
        let form = '';
        if (picked) {
            const f = all.find((x) => x.id === picked);
            if (f) form = `<div class="lab-form"><div><b>${esc(f.ko)}</b>${f.user ? '' : ` <span class="desc">${esc(f.id)}</span>`}</div><div class="desc">${esc(f.desc)}</div>`
                + f.params.map((p, i) => `<div class="row"><label>${esc(p.name)}${p.optional ? ' (선택)' : ''}</label>` + (p.type === 's' ? `<select data-p="${i}">${p.optional ? '<option value="">–</option>' : ''}${varOptions(has[Math.min(i, has.length - 1)] && !p.optional ? has[Math.min(i, has.length - 1)].var : '')}</select>`
                    : p.type === 's*' ? `<input type="text" data-p="${i}" value="${esc(has.map((it) => it.var).join(', '))}" title="자료 이름을 쉼표로 나열">`
                    : `<input type="text" data-p="${i}" value="${p.type === 'x' ? esc(has[i] ? has[i].var : '') : p.def == null ? '' : esc(String(p.def))}" placeholder="${p.type === 't' && p.def == null ? '예: 2026-09-01' : p.type === 'x' ? '자료 이름 또는 숫자' : ''}">`) + '</div>').join('')
                + (f.params.some((p) => p.type === 's' || p.type === 's*') && !ws.compare.on ? '<div class="row"><label></label><label style="width:auto"><input type="checkbox" id="lab-visible"> 화면에 보이는 구간만 계산</label></div>' : '')
                + `<div class="row"><label>결과 이름</label><input type="text" id="lab-pick-name" value="${esc(f.ko)}"></div><div class="row"><label></label><button type="button" class="act" data-a="apply"${has.length ? '' : ' disabled'}>적용</button></div>`
                + (has.length ? '' : '<div class="msg">먼저 왼쪽에서 자료를 추가하세요</div>') + '<div class="msg" id="lab-pick-msg"></div></div>';
        }
        box.innerHTML = `<div class="lab-form"><div class="desc">식 직접 쓰기 — 자료는 A, B… 이름으로, 공식은 한글·영문 이름 모두 됩니다. 예: <b>이동상관(변화율(A), 변화율(B), 60)</b></div>`
            + `<textarea id="lab-expr" spellcheck="false" placeholder="A / B * 100"></textarea><div class="row"><label>결과 이름</label><input type="text" id="lab-expr-name" placeholder="비워 두면 식이 이름"></div>`
            + `<div class="row"><label></label><button type="button" class="act" data-a="expr">${editing ? '고친 식 적용' : '적용'}</button>${editing ? '<button type="button" class="chip" data-a="cancel">취소</button>' : ''}</div><div class="msg" id="lab-expr-msg"></div></div>`
            + form + `<div class="lab-bar lab-fcats">${cats.map((c) => `<button type="button" class="chip${c === cat ? ' on' : ''}" data-cat="${esc(c)}">${esc(c)}</button>`).join('')}</div>`
            + cats.map((c) => {
                const list = all.filter((f) => f.cat === c);
                return `<div class="lab-fcat" data-cathead="${esc(c)}">${esc(c)} <small>${list.length}</small></div>`
                    + list.map((f) => `<button type="button" class="lab-fn${f.id === picked ? ' on' : ''}" data-fn="${esc(f.id)}" title="${esc(f.desc)}">${esc(f.ko)}<small>${esc(f.desc.length > 34 ? f.desc.slice(0, 33) + '…' : f.desc)}</small></button>`).join('');
            }).join('');
        renderSide.shown = picked;
        box.querySelectorAll(FIELDS).forEach((n) => {
            const k = n.id || 'p' + n.dataset.p;
            if (!(k in typed) || (!n.id.startsWith('lab-expr') && shownFor !== picked)) return;
            if (n.tagName !== 'SELECT' || [...n.options].some((o) => o.value === typed[k])) n.value = typed[k];
        });
    }
