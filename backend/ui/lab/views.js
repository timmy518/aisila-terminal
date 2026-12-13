
    // ---------------------------------------------------------------- 보기 (2026-10-11): 산점도 · 분포 · 수익률곡선 · 상관행렬. 결과 표는 차트 아래에
    const byVar = (name) => { const it = ws.items.find((x) => x.var === String(name).trim()); const s = it && valueOf(it); return F.isSeries(s) ? { it, s } : null; };
    const retsOf = (s) => { const t = [], v = []; let prev = NaN; s.v.forEach((x, i) => { if (typeof x !== 'number' || !isFinite(x)) return; if (isFinite(prev) && prev !== 0) { t.push(s.t[i]); v.push((x / prev - 1) * 100); } prev = x; }); return { t, v }; };
    const asWhat = (s) => (ws.view.what === 'ret' ? retsOf(s) : s);
    function viewBuild() {
        const v = ws.view, pick = (name) => byVar(name), empty = (text) => ({ spec: { xMode: 'number', panes: [] }, html: `<div class="cap">${esc(text)}</div>` });
        if (v.kind === 'scatter') {
            const a = pick(v.x), b = pick(v.y); if (!a || !b) return empty('산점도: 오른쪽 "보기"에서 가로·세로 자료를 고르세요');
            const [xs, ys] = (() => { const A = asWhat(a.s), B = asWhat(b.s), bv = F.alignTo(A, B), x = [], y = []; A.v.forEach((val, i) => { if (isFinite(val) && isFinite(bv[i])) { x.push(val); y.push(bv[i]); } }); return [x, y]; })();
            if (xs.length < 3) return empty('산점도: 같은 날짜에 값이 있는 쌍이 3개가 안 됩니다');
            const r = F.stats.ols(ys, [xs]), lo = Math.min(...xs), hi = Math.max(...xs), corr = F.stats.pearson(xs, ys), what = v.what === 'ret' ? ' (수익률 %)' : '';
            return { spec: { xMode: 'number', xUnit: '', panes: [{ log: { l: false }, series: [{ name: `${b.it.var} ${b.it.name}${what}`, color: b.it.color, type: 'dots', axis: 'l', x: xs, y: ys }, { name: '회귀선', color: '#888', type: 'line', axis: 'l', x: [lo, hi], y: [r.beta[0] + r.beta[1] * lo, r.beta[0] + r.beta[1] * hi] }] }] },
                html: tableHtml({ cols: ['항목', '값'], rows: [['가로', `${a.it.var} ${a.it.name}${what}`], ['세로', `${b.it.var} ${b.it.name}${what}`], ['쌍의 수', xs.length], ['상관계수', corr], ['기울기', r.beta[1]], ['절편', r.beta[0]], ['결정계수', r.r2], ['기울기 유의확률', r.p[1]]] }, '산점도 · 가로축이 ' + a.it.var + ', 세로축이 ' + b.it.var) };
        }
        if (v.kind === 'hist') {
            const a = pick(v.x); if (!a) return empty('분포: 오른쪽 "보기"에서 자료를 고르세요');
            const vals = asWhat(a.s).v.filter((x) => isFinite(x)), bins = Math.max(5, Math.min(200, Math.round(v.bins) || 40)); if (vals.length < 5) return empty('분포: 값이 5개가 안 됩니다');
            const lo = Math.min(...vals), hi = Math.max(...vals), w = (hi - lo) / bins || 1, count = new Array(bins).fill(0);
            vals.forEach((x) => { count[Math.min(bins - 1, Math.floor((x - lo) / w))]++; });
            const q = (p) => F.stats.quantile(vals, p), m = F.stats.mean(vals), sd = F.stats.sd(vals), what = v.what === 'ret' ? ' (수익률 %)' : '';
            return { spec: { xMode: 'number', xUnit: '', panes: [{ log: { l: false }, series: [{ name: `${a.it.var} ${a.it.name}${what} · 빈도`, color: a.it.color, type: 'bar', axis: 'l', x: count.map((_, i) => lo + (i + 0.5) * w), y: count }] }] },
                html: tableHtml({ cols: ['항목', '값'], rows: [['관측 수', vals.length], ['평균', m], ['표준편차', sd], ['왜도', vals.length > 2 ? F.stats.mean(vals.map((x) => ((x - m) / sd) ** 3)) : NaN], ['초과첨도', vals.length > 3 ? F.stats.mean(vals.map((x) => ((x - m) / sd) ** 4)) - 3 : NaN], ['최소', lo], ['5%', q(0.05)], ['25%', q(0.25)], ['중앙값', q(0.5)], ['75%', q(0.75)], ['95%', q(0.95)], ['최대', hi]] }, `분포 · 칸 ${bins}개`) };
        }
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
