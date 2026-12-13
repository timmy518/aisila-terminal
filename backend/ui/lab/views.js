    function viewBuild() {
        const v = ws.view, pick = (name) => byVar(name), empty = (text) => ({ spec: { xMode: 'number', panes: [] }, html: `<div class="cap">${esc(text)}</div>` });
        if (v.kind === 'scatter') return labScatter(v, pick, empty);
        if (v.kind === 'hist') return labHistogram(v, pick, empty);
        if (v.kind === 'curve') return labCurve(v, empty);
        if (v.kind === 'corr') {
            const names = String(v.vars || '').split(',').map((x) => x.trim()).filter(Boolean), list = names.map(byVar).filter(Boolean);
            if (list.length < 2) return { spec: null, html: '<div class="cap">상관행렬: 오른쪽 "보기"에서 자료 이름을 쉼표로 적으세요 (예: A, B, C)</div>' };
            const S = list.map((x) => asWhat(x.s)), M = S.map((a) => S.map((b) => { const bv = F.alignTo(a, b), xs = [], ys = []; a.v.forEach((val, i) => { if (isFinite(val) && isFinite(bv[i])) { xs.push(val); ys.push(bv[i]); } }); return xs.length > 2 ? F.stats.pearson(xs, ys) : NaN; }));
            const cell = (r) => { const t = isFinite(r) ? r : 0, bg = t >= 0 ? `rgba(34,221,102,${(Math.abs(t) * 0.55).toFixed(2)})` : `rgba(255,68,68,${(Math.abs(t) * 0.55).toFixed(2)})`; return `<td style="background:${bg};text-align:center">${isFinite(r) ? r.toFixed(2) : '–'}</td>`; };
            const html = `<div class="cap">상관행렬 · ${v.what === 'ret' ? '수익률' : '값'} 기준 · 피어슨 상관계수 (초록 +, 빨강 −)</div><table><thead><tr><th></th>${list.map((x) => `<th>${esc(x.it.var)}</th>`).join('')}</tr></thead><tbody>${list.map((x, i) => `<tr><td title="${esc(x.it.name)}">${esc(x.it.var)} ${esc(x.it.name.slice(0, 14))}</td>${M[i].map(cell).join('')}</tr>`).join('')}</tbody></table>`;
            return { spec: null, html };
        }
        return empty('');
    }
