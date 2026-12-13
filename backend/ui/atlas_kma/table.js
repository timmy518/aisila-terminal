    const firstList = (x, depth) => {  // JSON 응답에서 첫 '사전의 목록'을 찾는다 (공공데이터포털 꼴: response.body.items.item)
        if (Array.isArray(x)) { if (x.length && x.every((r) => r && typeof r === 'object' && !Array.isArray(r))) return x; for (const v of x) { const f = firstList(v, depth + 1); if (f) return f; } return null; }
        if (x && typeof x === 'object' && depth < 8) for (const v of Object.values(x)) { const f = firstList(v, depth + 1); if (f) return f; }
        return null;
    };
    function grid(head, rows, total) {
        const shown = rows.slice(0, 800), width = Math.max(head.length, ...shown.map((r) => r.length));
        const cols = head.length === width ? head : Array.from({ length: width }, (_, i) => head.length && Math.abs(head.length - width) <= 1 && head[i] ? head[i] : String(i + 1));
        return `<div class="dim">${num(total)}줄${total > shown.length ? ` 가운데 앞 ${shown.length}줄` : ''}</div><table><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>`
            + shown.map((r) => `<tr>${Array.from({ length: width }, (_, i) => `<td>${esc(r[i] == null ? '' : typeof r[i] === 'object' ? JSON.stringify(r[i]) : r[i])}</td>`).join('')}</tr>`).join('') + '</tbody></table>';
    }

