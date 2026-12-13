
    // ---------------------------------------------------------------- 값 다루기
    const isSeries = (x) => x && typeof x === 'object' && Array.isArray(x.t) && Array.isArray(x.v);
    const isTable = (x) => x && typeof x === 'object' && x.table === true;
    const ok = (v) => typeof v === 'number' && isFinite(v);
    const mk = (t, v, from) => ({ t, v, freq: from && from.freq });
    const table = (cols, rows, title) => ({ table: true, cols, rows, title: title || '' });
    const STALE = { D: 10, W: 21, M: 70, Q: 200, A: 760 };  // 주기별로, 이만큼 지난 값은 이어 쓰지 않는다 (날짜 수)
    function freqOf(s) {
        if (s.freq) return s.freq;
        const gaps = []; for (let i = 1; i < s.t.length; i++) gaps.push(s.t[i] - s.t[i - 1]);
        gaps.sort((a, b) => a - b);
        const g = gaps.length ? gaps[gaps.length >> 1] : 1;
        return g <= 4 ? 'D' : g <= 9 ? 'W' : g <= 35 ? 'M' : g <= 100 ? 'Q' : 'A';
    }
    const PER_YEAR = { D: 252, W: 52, M: 12, Q: 4, A: 1 };
