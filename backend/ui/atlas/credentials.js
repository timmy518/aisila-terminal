    // 열쇠 넣기 (2026-10-27 사용자 "그거 열쇠넣는줄 만들어줘봐"): 고르고 · 붙여 넣고 · 저장 → POST keys (서버가 KEYS 에 있는 이름만 받는다)
    function keyForm(show) {
        let f = el('at-keyform');
        if (!f) {
            f = document.createElement('div'); f.id = 'at-keyform'; f.className = 'at-keyform'; f.hidden = true;
            el('at-keys').insertAdjacentElement('afterend', f);
            f.onclick = (ev) => {
                const a = ev.target.dataset && ev.target.dataset.kf;
                if (a === 'close') { f.hidden = true; return; }
                if (a !== 'save' && a !== 'clear') return;
                const name = el('at-kf-name').value, value = a === 'clear' ? '' : el('at-kf-val').value.trim(), msg = el('at-kf-msg');
                if (a === 'save' && !value) { msg.textContent = '열쇠를 붙여 넣어 주세요'; return; }
                if (a === 'clear' && !confirm(`${name} 열쇠를 지울까요?`)) return;
                msg.textContent = '저장하는 중...';
                fetch(API + 'keys', { method: 'POST', credentials: 'same-origin', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name, value }) })
                    .then((r) => r.json().then((b) => ({ ok: r.ok, b })))
                    .then(({ ok, b }) => {
                        if (!ok) { msg.textContent = '저장하지 못했습니다: ' + (b.detail || ''); return; }
                        conf.keys[name] = b.set; el('at-kf-val').value = ''; renderLayers(); keyOptions(); keyHelp();
                        msg.textContent = b.set ? `${name} 저장함 — 10초 안에 반영 (다시 켤 필요 없음)` : `${name} 지움`;
                    }).catch(() => { msg.textContent = '저장하지 못했습니다 (서버 연결)'; });
            };
            f.onchange = (ev) => { if (ev.target.id === 'at-kf-name') keyHelp(); };
        }
        f.hidden = !show; if (!show) return;
        f.innerHTML = `<div class="at-kf-row"><select id="at-kf-name"></select></div><div class="at-kf-help" id="at-kf-help"></div>`
            + `<div class="at-kf-row"><input id="at-kf-val" type="password" autocomplete="off" spellcheck="false" placeholder="열쇠를 붙여 넣기 (값은 다시 보이지 않음)"></div>`
            + `<div class="at-kf-row"><button type="button" data-kf="save">저장</button><button type="button" data-kf="clear">지우기</button><button type="button" data-kf="close">닫기</button></div><div class="at-kf-msg" id="at-kf-msg"></div>`;
        keyOptions(); keyHelp(); el('at-kf-val').focus();
    }
    function keyOptions() {
        const sel = el('at-kf-name'); if (!sel) return;
        const cur = sel.value, names = Object.keys(conf.keys), first = ['ioc_slsmf_key'].find((k) => k in conf.keys && !conf.keys[k]) || names.find((k) => !conf.keys[k]) || names[0];  // 비어 있는 조위계 열쇠부터
        sel.innerHTML = names.map((k) => `<option value="${esc(k)}">${conf.keys[k] ? '● ' : '○ '}${esc(k)} — ${esc((conf.key_for || {})[k] || '')}</option>`).join('');
        sel.value = cur && names.includes(cur) ? cur : first;
    }
    function keyHelp() { const n = el('at-kf-name') && el('at-kf-name').value, b = el('at-kf-help'); if (b) b.textContent = n ? `발급: ${KEY_HELP[n] || '-'} · 지금 ${conf.keys[n] ? '넣어 둔 값 있음 (새로 넣으면 바뀜)' : '비어 있음'}` : ''; }
    function renderCount(l) {
        const box = el('at-n-' + l.id), s = live[l.id]; if (!box) return;
        const missing = l.need && !conf.keys[l.need];
        if (!state.on[l.id]) { box.textContent = missing ? l.partial || '열쇠 필요' : ''; return; }
        box.textContent = !s ? '' : [s.count != null ? s.count.toLocaleString('en-US') : '', s.note || (missing && l.partial) || ''].filter(Boolean).join(' · ');
    }
