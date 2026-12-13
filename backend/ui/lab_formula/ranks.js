    function ranks(a) {  // 같은 값은 평균 순위
        const idx = a.map((v, i) => i).sort((i, j) => a[i] - a[j]), r = new Array(a.length);
        for (let i = 0; i < idx.length;) { let j = i; while (j + 1 < idx.length && a[idx[j + 1]] === a[idx[i]]) j++; const avg = (i + j) / 2 + 1; for (let k = i; k <= j; k++) r[idx[k]] = avg; i = j + 1; }
        return r;
    }
    function kendall(x, y) {  // tau-b
        let con = 0, dis = 0, tx = 0, ty = 0; const n = x.length;
        for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) { const a = Math.sign(x[i] - x[j]), b = Math.sign(y[i] - y[j]); if (a === 0 && b === 0) continue; if (a === 0) tx++; else if (b === 0) ty++; else if (a === b) con++; else dis++; }
        const d = Math.sqrt((con + dis + tx) * (con + dis + ty));
        return d ? (con - dis) / d : NaN;
    }
