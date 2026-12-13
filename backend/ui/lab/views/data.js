
    // ---------------------------------------------------------------- 보기 (2026-10-11): 산점도 · 분포 · 수익률곡선 · 상관행렬. 결과 표는 차트 아래에
    const byVar = (name) => { const it = ws.items.find((x) => x.var === String(name).trim()); const s = it && valueOf(it); return F.isSeries(s) ? { it, s } : null; };
    const retsOf = (s) => { const t = [], v = []; let prev = NaN; s.v.forEach((x, i) => { if (typeof x !== 'number' || !isFinite(x)) return; if (isFinite(prev) && prev !== 0) { t.push(s.t[i]); v.push((x / prev - 1) * 100); } prev = x; }); return { t, v }; };
    const asWhat = (s) => (ws.view.what === 'ret' ? retsOf(s) : s);
