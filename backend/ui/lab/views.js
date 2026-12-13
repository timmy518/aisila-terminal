    function viewBuild() {
        const v = ws.view, pick = (name) => byVar(name), empty = (text) => ({ spec: { xMode: 'number', panes: [] }, html: `<div class="cap">${esc(text)}</div>` });
        if (v.kind === 'scatter') return labScatter(v, pick, empty);
        if (v.kind === 'hist') return labHistogram(v, pick, empty);
        if (v.kind === 'curve') {
            const pairs = String(v.curve || '').split(',').map((p) => p.trim()).filter(Boolean).map((p) => { const m = p.match(/^([A-Za-z]\d*)\s*=\s*([\d.]+)$/); return m ? [m[1], Number(m[2])] : null; }).filter((p) => p && byVar(p[0])).sort((p, q) => p[1] - q[1]);
            if (pairs.length < 2) return empty('수익률곡선: 오른쪽 "보기"에서 "A=0.25, B=2, C=10"처럼 자료마다 만기(년)를 적으세요');
            const last = Math.max(...pairs.map(([n]) => { const s = byVar(n).s; return s.t[s.t.length - 1]; }));
            const want = String(v.dates || '').split(',').map((d) => d.trim()).filter(Boolean);
            const days = want.length ? want.map((d) => { try { return [d, F.toDay(d)]; } catch (e) { return null; } }).filter(Boolean) : [['최근', last], ['1달 전', last - 30], ['3달 전', last - 91], ['1년 전', last - 365]];
            const colors = ['#ffb000', '#00bfff', '#22dd66', '#b388ff', '#ff4444', '#e6d35c'];
            const rowsAt = days.map(([label, d]) => [label, pairs.map(([n]) => { const s = byVar(n).s, i = F.indexAt(s, d); return i >= 0 && d - s.t[i] <= 40 ? s.v[i] : NaN; })]);
            return { spec: { xMode: 'number', xUnit: '년', panes: [{ log: { l: false }, series: rowsAt.map(([label, ys], k) => ({ name: label, color: colors[k % colors.length], type: 'line', width: 2, axis: 'l', x: pairs.map((p) => p[1]), y: ys })) }] },
                html: tableHtml({ cols: ['시점'].concat(pairs.map(([n, y]) => `${y}년 (${n})`)).concat(['장단기 차 (끝−처음)']), rows: rowsAt.map(([label, ys]) => [label].concat(ys).concat([ys[ys.length - 1] - ys[0]])) }, '수익률곡선 · 그 날짜(또는 직전 40일 안)의 값') };
        }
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
