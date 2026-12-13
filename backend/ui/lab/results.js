
    // ---------------------------------------------------------------- 가운데 아래: 숫자·표 결과
    function tableHtml(tb, cap) {
        const cell = (v) => (typeof v === 'number' ? num(v) : esc(String(v == null ? '' : v)));
        return `<div class="cap">${esc(cap || tb.title || '')}</div><table><thead><tr>${tb.cols.map((c) => `<th>${esc(String(c))}</th>`).join('')}</tr></thead><tbody>${tb.rows.map((r) => `<tr>${r.map((v) => `<td>${cell(v)}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
    }
    function renderResults() {
        let html = '';
        if (((ws.view && ws.view.on) || ws.compare.on) && cmp) html += cmp.html;
        const nums = ws.items.filter((it) => typeof valueOf(it) === 'number');
        if (nums.length) html += tableHtml({ cols: ['이름', '값', '식'], rows: nums.map((it) => [`${it.var} ${it.name}`, valueOf(it), it.expr]) }, '숫자 결과');
        ws.items.filter((it) => F.isTable(valueOf(it))).forEach((it) => { html += tableHtml(valueOf(it), `${it.var} ${it.name}`); });
        el('lab-results').innerHTML = html;
        el('lab-results').style.display = html ? '' : 'none';
    }
