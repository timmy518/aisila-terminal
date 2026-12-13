    function applyPicked() {
        const all = F.FUNCS.concat(userFns()), f = all.find((x) => x.id === picked), box = el('lab-sidebox'), say = (t) => { el('lab-pick-msg').textContent = t; };
        const range = el('lab-visible') && el('lab-visible').checked && chart.xs.length ? chart.range() : null;
        const wrap = (v) => (range ? `구간(${v}, '${F.dayText(range[0])}', '${F.dayText(range[1])}')` : v), args = [];
        let skipped = false;  // 선택 입력을 비워 두고 건너뛰면, 그 뒤의 입력은 '이름=값'으로 적는다
        for (let i = 0; i < f.params.length; i++) {
            const p = f.params[i], raw = box.querySelector(`[data-p="${i}"]`).value.trim(), put = (text) => args.push(skipped ? `${p.name}=${text}` : text);
            if (!raw) { if (p.optional) { skipped = true; continue; } return say(`"${p.name}"을(를) 채워 주세요`); }
            if (p.type === 's') put(wrap(raw)); else if (p.type === 's*') args.push(...raw.split(',').map((v) => v.trim()).filter(Boolean).map(wrap)); else if (p.type === 't') put(`'${raw.replace(/'/g, '')}'`); else put(raw);
        }
        const name = el('lab-pick-name').value.trim();
        try { addFormula(`${f.ko}(${args.join(', ')})`, name === f.ko ? '' : name); } catch (e) { say(e.message); }
    }
    function onSide(ev) {
        const t = ev.target, a = t.dataset.a;
        if (t.dataset.cat) {  // 분류 단추: 거르지 않고 그 분류 머리로 스크롤 (위에 붙은 단추 줄 바로 아래로)
            const box = el('lab-sidebox'), bar = box.querySelector('.lab-fcats'), head = [...box.querySelectorAll('[data-cathead]')].find((h) => h.dataset.cathead === t.dataset.cat);
            renderSide.cat = t.dataset.cat;
            bar.querySelectorAll('[data-cat]').forEach((b) => b.classList.toggle('on', b === t));
            if (head) box.scrollTop += head.getBoundingClientRect().top - box.getBoundingClientRect().top - bar.offsetHeight;
            return;
        }
        const fn = t.closest('[data-fn]');
        if (fn) { picked = fn.dataset.fn; renderSide(); el('lab-sidebox').scrollTop = 0; return; }
        if (a === 'apply') return applyPicked();
        if (a === 'expr') { const text = el('lab-expr').value.trim(), name = el('lab-expr-name').value.trim(); if (!text) return; try { F.parse(text); el('lab-expr').value = el('lab-expr-name').value = ''; addFormula(text, name); } catch (e) { el('lab-expr-msg').textContent = e.message; } return; }
        if (a === 'cancel') { editing = null; return renderSide(); }
        if (a) onSideAction(a, t);
    }
