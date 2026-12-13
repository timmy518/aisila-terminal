    // b의 값을 a의 날짜에 맞춘다: 그 날짜 이전의 가장 가까운 값
    function alignTo(a, b) {
        const out = new Array(a.t.length), limit = STALE[freqOf(b)] || 10;
        let j = -1;
        for (let i = 0; i < a.t.length; i++) {
            while (j + 1 < b.t.length && b.t[j + 1] <= a.t[i]) j++;
            let k = j; while (k >= 0 && !ok(b.v[k]) && a.t[i] - b.t[k] <= limit) k--;
            out[i] = k >= 0 && ok(b.v[k]) && a.t[i] - b.t[k] <= limit ? b.v[k] : NaN;
        }
        return out;
    }
    const vals = (s) => s.v.filter(ok);  // 빈값을 뺀 값들
    function pairs(a, b) {  // 두 자료에서 같이 값이 있는 쌍만
        const bv = alignTo(a, b), x = [], y = [];
        for (let i = 0; i < a.v.length; i++) if (ok(a.v[i]) && ok(bv[i])) { x.push(a.v[i]); y.push(bv[i]); }
        return [x, y];
    }
    const toDay = (v) => {  // '2026-09-01', '2026-09', '2026' 또는 날짜 수
        if (typeof v === 'number') return v;
        const m = String(v).trim().match(/^(\d{4})(?:[-./](\d{1,2})(?:[-./](\d{1,2}))?)?$/);
        if (!m) throw new Error(`날짜를 읽을 수 없습니다: ${v}`);
        return Math.round(Date.UTC(+m[1], +(m[2] || 1) - 1, +(m[3] || 1)) / 86400000);
    };
    const dayText = (d) => new Date(d * 86400000).toISOString().slice(0, 10);
    const indexAt = (s, day) => { let lo = 0, hi = s.t.length - 1, at = -1; while (lo <= hi) { const mid = (lo + hi) >> 1; if (s.t[mid] <= day) { at = mid; lo = mid + 1; } else hi = mid - 1; } return at; };  // 그 날짜 이전의 마지막 칸
