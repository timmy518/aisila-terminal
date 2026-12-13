    const PAD = { top: 4, bottom: 20, gap: 6 }, AXIS_W = 58, AXIS_W2 = 50, AXIS_W2_MIN = 34, FONT = '11px "D2Coding", "Consolas", monospace';
    // 축 이름: 'l'·'r'(쪽의 1번째), 'l2'·'r2'…(몇 번째든 — 10-28 사용자 "그거 사용자 의향에 따라 더늘어나게": 쪽마다 4개 상한을 없앴다)
    const axisOf = (s) => { const a = String(s.axis || 'l'); return /^[lr]\d*$/.test(a) ? (a.slice(1) === '1' ? a[0] : a) : 'l'; };
    const sideOf = (a) => a[0], slotOf = (a) => Number(a.slice(1) || 1);
    const axisName = (a) => (sideOf(a) === 'r' ? '오른쪽' : '왼쪽') + (slotOf(a) > 1 ? ' ' + slotOf(a) : '');
    const byAxis = (a, b) => slotOf(a) - slotOf(b) || (sideOf(a) === sideOf(b) ? 0 : sideOf(a) === 'l' ? -1 : 1);
    const css = (name, fallback) => (getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback);
    const finite = (v) => typeof v === 'number' && isFinite(v);
    const dayText = (d) => new Date(d * 86400000).toISOString().slice(0, 10);
    function fmt(v, span) {  // 축과 풍선에 쓰는 숫자 표기
        if (!finite(v)) return '–';
        const a = Math.abs(v);
        if (a >= 1e12) return (v / 1e12).toFixed(2) + 'T'; if (a >= 1e9) return (v / 1e9).toFixed(2) + 'B'; if (a >= 1e6) return (v / 1e6).toFixed(2) + 'M';
        const s = span == null ? a : Math.abs(span), digits = s >= 1000 ? 0 : s >= 20 ? 1 : s >= 1 ? 2 : s >= 0.05 ? 3 : 4;
        return v.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits });
    }
