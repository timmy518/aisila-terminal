    const h = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
//     const jst = (t) => Date.UTC(+t.slice(0, 4), +t.slice(4, 6) - 1, +t.slice(6, 8), +t.slice(8, 10) - 9, +t.slice(10, 12), +t.slice(12, 14));  // 'YYYYMMDDHHMMSS'(일본·한국 시각) → ms
//     const hhmmss = (t) => `${t.slice(8, 10)}:${t.slice(10, 12)}:${t.slice(12, 14)}`;
    const shindo = (v) => SHINDO[String(v || '').replace('弱', '-').replace('強', '+')] || null;
    const shindoText = (v) => { const s = shindo(v); return s ? s[0] : String(v || '').replace('弱', '약').replace('強', '강').replace('不明', '모름') || '–'; };
//     // 실시간 진도(계측 진도에 해당하는 값) → 기상청 진도 계급
//     const rtClass = (v) => (v == null ? null : v < 0.5 ? '0' : v < 1.5 ? '1' : v < 2.5 ? '2' : v < 3.5 ? '3' : v < 4.5 ? '4' : v < 5.0 ? '5-' : v < 5.5 ? '5+' : v < 6.0 ? '6-' : v < 6.5 ? '6+' : '7');
//     const rtBadge = (v) => { const s = SHINDO[rtClass(v)] || SHINDO[0]; return `<span class="jq-si" style="background:${s[1]}" title="실시간 진도 ${v.toFixed(1)}">${s[0]}</span>`; };
