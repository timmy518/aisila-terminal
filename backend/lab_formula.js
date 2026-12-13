// 랩 탭의 공식 엔진: 식을 읽어서(parse) 자료에 적용한다(evaluate). 화면 없이도 돌아가므로 node로 시험할 수 있다.
//
// 값의 종류는 셋이다.
//   숫자          : 3.14
//   자료(시계열)   : { t: [날짜 수...], v: [값...], o, h, l(봉 자료일 때) }  — t는 1970-01-01부터의 날짜 수, 오름차순. 빈값은 NaN
//   표            : { table: true, cols: [...], rows: [[...], ...] }
// 자료 둘을 함께 계산할 때는 왼쪽 자료의 날짜를 기준으로 하고, 오른쪽은 그 날짜 이전의 가장 가까운 값을 쓴다 (일별 × 월별도 그대로 계산된다).
// 공식을 추가하려면 맨 아래 def(...) 한 줄을 더하면 되고, 화면의 공식 목록에도 저절로 나온다.
(function (root) {
    'use strict';

    // ---------------------------------------------------------------- 식 읽기
    const RE_TOKEN = /\s*(?:(\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)|'([^']*)'|"([^"]*)"|([A-Za-z_À-￿][\wÀ-￿]*)|(<=|>=|==|!=|&&|\|\||[-+*\/^%(),<>=!]))/y;
    function tokenize(text) {
        const out = [];
        RE_TOKEN.lastIndex = 0;
        while (RE_TOKEN.lastIndex < text.length) {
            const at = RE_TOKEN.lastIndex, m = RE_TOKEN.exec(text);
            if (!m) { if (!text.slice(at).trim()) break; throw new Error(`식을 읽을 수 없습니다: "${text.slice(at, at + 12).trim()}" 부근`); }
            if (m[1] != null) out.push({ k: 'num', v: Number(m[1]) });
            else if (m[2] != null || m[3] != null) out.push({ k: 'str', v: m[2] != null ? m[2] : m[3] });
            else if (m[4] != null) out.push({ k: 'id', v: m[4] });
            else out.push({ k: 'op', v: m[5] });
        }
        return out;
    }
    function parse(text) {
        const toks = tokenize(String(text));
        let pos = 0;
        const peek = (v) => pos < toks.length && toks[pos].k === 'op' && toks[pos].v === v;
        const eat = (v) => { if (!peek(v)) throw new Error(`"${v}"가 있어야 할 자리입니다`); pos++; };
        const binary = (next, ops) => () => { let a = next(); while (pos < toks.length && toks[pos].k === 'op' && ops.includes(toks[pos].v)) { const op = toks[pos++].v; a = { k: 'bin', op, a, b: next() }; } return a; };
        function primary() {
            const t = toks[pos++];
            if (!t) throw new Error('식이 중간에 끝났습니다');
            if (t.k === 'num' || t.k === 'str') return t;
            if (t.k === 'op' && t.v === '(') { const e = expr(); eat(')'); return e; }
            if (t.k !== 'id') throw new Error(`"${t.v}"는 여기 올 수 없습니다`);
            if (!peek('(')) return { k: 'var', name: t.v };
            pos++;
            const args = [], named = {};
            while (!peek(')')) {
                if (toks[pos] && toks[pos].k === 'id' && toks[pos + 1] && toks[pos + 1].k === 'op' && toks[pos + 1].v === '=') { const name = toks[pos].v; pos += 2; named[name] = expr(); }
                else args.push(expr());
                if (!peek(')')) eat(',');
            }
            pos++;
            return { k: 'call', name: t.v, args, named };
        }
        const power = () => { const a = primary(); if (peek('^')) { pos++; return { k: 'bin', op: '^', a, b: unary() }; } return a; };
        function unary() { if (peek('-') || peek('!')) { const op = toks[pos++].v; return { k: 'un', op, a: unary() }; } if (peek('+')) { pos++; return unary(); } return power(); }
        const mul = binary(unary, ['*', '/', '%']), add = binary(mul, ['+', '-']), cmp = binary(add, ['<', '>', '<=', '>=', '==', '!=']), and = binary(cmp, ['&&']), expr = binary(and, ['||']);
        const tree = expr();
        if (pos < toks.length) throw new Error(`"${toks[pos].v}" 뒤를 읽을 수 없습니다`);
        return tree;
    }
    // "이름(가, 나) = 식" 꼴의 커스텀 공식 정의를 읽는다
    function parseDefinition(text) {
        const m = String(text).match(/^\s*([A-Za-z_À-￿][\wÀ-￿]*)\s*\(([^)]*)\)\s*=\s*([\s\S]+)$/);
        if (!m) throw new Error('커스텀 공식은 "이름(입력1, 입력2) = 식" 꼴로 씁니다');
        const params = m[2].split(',').map((p) => p.trim()).filter(Boolean);
        if (params.some((p) => !/^[A-Za-z_À-￿][\wÀ-￿]*$/.test(p))) throw new Error('입력 이름에는 글자·숫자·밑줄만 쓸 수 있습니다');
        return { name: m[1], params, body: m[3].trim(), ast: parse(m[3]) };
    }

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

    // ---------------------------------------------------------------- 통계 계산 (배열에 대해)
    const sum = (a) => a.reduce((t, v) => t + v, 0);
    const mean = (a) => a.length ? sum(a) / a.length : NaN;
    const variance = (a, pop) => { const n = a.length; if (n < (pop ? 1 : 2)) return NaN; const m = mean(a); return a.reduce((t, v) => t + (v - m) * (v - m), 0) / (pop ? n : n - 1); };
    const sd = (a, pop) => Math.sqrt(variance(a, pop));
    const sorted = (a) => a.slice().sort((x, y) => x - y);
    function quantile(a, q) { if (!a.length) return NaN; const s = sorted(a), p = (s.length - 1) * q, lo = Math.floor(p), hi = Math.ceil(p); return s[lo] + (s[hi] - s[lo]) * (p - lo); }
    function covar(x, y) { const n = x.length; if (n < 2) return NaN; const mx = mean(x), my = mean(y); let t = 0; for (let i = 0; i < n; i++) t += (x[i] - mx) * (y[i] - my); return t / (n - 1); }
    function pearson(x, y, w) {
        const n = x.length; if (n < 2) return NaN;
        const ws = w || x.map(() => 1), sw = sum(ws); let mx = 0, my = 0;
        for (let i = 0; i < n; i++) { mx += ws[i] * x[i]; my += ws[i] * y[i]; }
        mx /= sw; my /= sw;
        let sxy = 0, sxx = 0, syy = 0;
        for (let i = 0; i < n; i++) { const dx = x[i] - mx, dy = y[i] - my; sxy += ws[i] * dx * dy; sxx += ws[i] * dx * dx; syy += ws[i] * dy * dy; }
        return sxx > 0 && syy > 0 ? sxy / Math.sqrt(sxx * syy) : NaN;
    }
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
    // 최소제곱 회귀. X는 설명변수 열들의 배열(상수항은 여기서 붙인다). 가중치 w는 선택
    function ols(y, X, w) {
        const n = y.length, k = X.length + 1, cols = [y.map(() => 1)].concat(X), ws = w || y.map(() => 1);
        const A = Array.from({ length: k }, () => new Array(k + 1).fill(0));
        for (let r = 0; r < k; r++) { for (let c = 0; c < k; c++) { let t = 0; for (let i = 0; i < n; i++) t += ws[i] * cols[r][i] * cols[c][i]; A[r][c] = t; } let t = 0; for (let i = 0; i < n; i++) t += ws[i] * cols[r][i] * y[i]; A[r][k] = t; }
        const inv = Array.from({ length: k }, (_, r) => Array.from({ length: k }, (_, c) => (r === c ? 1 : 0)));
        for (let c = 0; c < k; c++) {  // 가우스-조르당 소거 (역행렬도 같이 구한다: 표준오차에 쓴다)
            let p = c; for (let r = c + 1; r < k; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r;
            if (Math.abs(A[p][c]) < 1e-12) throw new Error('회귀를 계산할 수 없습니다 (설명변수가 서로 겹치거나 값이 모자랍니다)');
            [A[c], A[p]] = [A[p], A[c]]; [inv[c], inv[p]] = [inv[p], inv[c]];
            const d = A[c][c]; for (let j = 0; j <= k; j++) A[c][j] /= d; for (let j = 0; j < k; j++) inv[c][j] /= d;
            for (let r = 0; r < k; r++) if (r !== c) { const f = A[r][c]; if (f) { for (let j = 0; j <= k; j++) A[r][j] -= f * A[c][j]; for (let j = 0; j < k; j++) inv[r][j] -= f * inv[c][j]; } }
        }
        const beta = A.map((row) => row[k]), fit = y.map((_, i) => beta.reduce((t, b, j) => t + b * cols[j][i], 0)), sw = sum(ws);
        const my = y.reduce((t, v, i) => t + ws[i] * v, 0) / sw;
        let sse = 0, sst = 0; for (let i = 0; i < n; i++) { sse += ws[i] * (y[i] - fit[i]) ** 2; sst += ws[i] * (y[i] - my) ** 2; }
        const df = n - k, s2 = df > 0 ? sse / df : NaN, se = inv.map((row, j) => Math.sqrt(s2 * row[j])), tv = beta.map((b, j) => b / se[j]);
        return { beta, se, t: tv, p: tv.map((v) => (df > 0 ? 2 * (1 - tcdf(Math.abs(v), df)) : NaN)), r2: sst > 0 ? 1 - sse / sst : NaN, n, df, fit, resid: y.map((v, i) => v - fit[i]) };
    }
    const polyX = (n, deg) => Array.from({ length: deg }, (_, d) => Array.from({ length: n }, (_, i) => i ** (d + 1)));  // 0,1,2…를 x로 한 다항식 항들
    // 확률분포 (유의확률 계산용)
    function lgamma(x) { const c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.001208650973866179, -0.000005395239384953]; let y = x, t = x + 5.5; t -= (x + 0.5) * Math.log(t); let s = 1.000000000190015; for (let j = 0; j < 6; j++) s += c[j] / ++y; return -t + Math.log(2.5066282746310005 * s / x); }
    function betainc(x, a, b) {  // 정규화 불완전 베타함수 (연분수)
        if (x <= 0) return 0; if (x >= 1) return 1;
        const bt = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x));
        const cf = (x, a, b) => { let c = 1, d = 1 - (a + b) * x / (a + 1); if (Math.abs(d) < 1e-30) d = 1e-30; d = 1 / d; let h = d;
            for (let m = 1; m <= 200; m++) { const m2 = 2 * m; let aa = m * (b - m) * x / ((a + m2 - 1) * (a + m2)); d = 1 + aa * d; if (Math.abs(d) < 1e-30) d = 1e-30; c = 1 + aa / c; if (Math.abs(c) < 1e-30) c = 1e-30; d = 1 / d; h *= d * c;
                aa = -(a + m) * (a + b + m) * x / ((a + m2) * (a + m2 + 1)); d = 1 + aa * d; if (Math.abs(d) < 1e-30) d = 1e-30; c = 1 + aa / c; if (Math.abs(c) < 1e-30) c = 1e-30; d = 1 / d; const del = d * c; h *= del; if (Math.abs(del - 1) < 3e-12) break; }
            return h; };
        return x < (a + 1) / (a + b + 2) ? bt * cf(x, a, b) / a : 1 - bt * cf(1 - x, b, a) / b;
    }
    const tcdf = (t, df) => { const x = df / (df + t * t), p = 0.5 * betainc(x, df / 2, 0.5); return t >= 0 ? 1 - p : p; };
    const corrP = (r, n) => (n > 2 && Math.abs(r) < 1 ? 2 * (1 - tcdf(Math.abs(r) * Math.sqrt((n - 2) / (1 - r * r)), n - 2)) : n > 2 ? 0 : NaN);

    // ---------------------------------------------------------------- 자료에 대한 계산 틀
    const map = (s, f) => mk(s.t, s.v.map((v, i) => (ok(v) ? f(v, i) : NaN)), s);
    function shiftCalc(s, n, f) { n = Math.round(n); return mk(s.t, s.v.map((v, i) => (i - n >= 0 && i - n < s.v.length && ok(v) && ok(s.v[i - n]) ? f(v, s.v[i - n]) : NaN)), s); }
    // 이동 계산: 최근 n개 값(빈값 없이 n개가 찼을 때만)으로 f를 계산
    function roll(s, n, f) {
        n = Math.max(1, Math.round(n));
        const out = new Array(s.v.length).fill(NaN);
        for (let i = n - 1; i < s.v.length; i++) { const w = s.v.slice(i - n + 1, i + 1); if (w.every(ok)) out[i] = f(w, i); }
        return mk(s.t, out, s);
    }
    function roll2(a, b, n, f) {
        n = Math.max(2, Math.round(n));
        const bv = alignTo(a, b), out = new Array(a.v.length).fill(NaN);
        for (let i = n - 1; i < a.v.length; i++) { const x = a.v.slice(i - n + 1, i + 1), y = bv.slice(i - n + 1, i + 1); if (x.every(ok) && y.every(ok)) out[i] = f(x, y); }
        return mk(a.t, out, a);
    }
    const slopeOf = (y, x, w) => { const r = ols(y, [x || y.map((_, i) => i)], w); return r.beta[1]; };
    function agoChange(s, days) {  // 약 days일 전 값 대비 변화율(%)
        return mk(s.t, s.v.map((v, i) => { const j = indexAt(s, s.t[i] - days); return ok(v) && j >= 0 && ok(s.v[j]) && s.t[i] - s.t[j] <= days * 1.2 + 10 && s.v[j] !== 0 ? (v / s.v[j] - 1) * 100 : NaN; }), s);
    }
    function resample(s, to, how) {
        const keyOf = { W: (d) => Math.floor((d + 3) / 7), M: (d) => { const x = new Date(d * 86400000); return x.getUTCFullYear() * 12 + x.getUTCMonth(); }, Q: (d) => { const x = new Date(d * 86400000); return x.getUTCFullYear() * 4 + Math.floor(x.getUTCMonth() / 3); }, A: (d) => new Date(d * 86400000).getUTCFullYear() }[to];
        if (!keyOf) throw new Error("주기는 'W'(주), 'M'(월), 'Q'(분기), 'A'(연) 중 하나입니다");
        const pick = { last: (a) => a[a.length - 1], first: (a) => a[0], mean, sum, max: (a) => Math.max(...a), min: (a) => Math.min(...a) }[how || 'last'];
        if (!pick) throw new Error("모으는 방법은 'last', 'first', 'mean', 'sum', 'max', 'min' 중 하나입니다");
        const t = [], v = []; let bucket = [], key = null, lastDay = 0;
        const flush = () => { if (bucket.length) { t.push(lastDay); v.push(pick(bucket)); } bucket = []; };
        s.t.forEach((d, i) => { if (!ok(s.v[i])) return; const k = keyOf(d); if (k !== key) { flush(); key = k; } bucket.push(s.v[i]); lastDay = d; });
        flush();
        return { t, v, freq: to };
    }
    function ccfRows(a, b, maxlag) {  // 시차 k: a(t)와 b(t-k)의 상관. k>0이면 b가 앞선다
        const bv = alignTo(a, b), rows = [];
        for (let k = -maxlag; k <= maxlag; k++) { const x = [], y = []; for (let i = 0; i < a.v.length; i++) { const j = i - k; if (j >= 0 && j < bv.length && ok(a.v[i]) && ok(bv[j])) { x.push(a.v[i]); y.push(bv[j]); } } rows.push([k, pearson(x, y), x.length]); }
        return rows;
    }
    function dtw(x, y) { const n = x.length, m = y.length; let prev = new Array(m + 1).fill(Infinity); prev[0] = 0; for (let i = 1; i <= n; i++) { const cur = new Array(m + 1).fill(Infinity); for (let j = 1; j <= m; j++) cur[j] = Math.abs(x[i - 1] - y[j - 1]) + Math.min(prev[j], cur[j - 1], prev[j - 1]); prev = cur; } return prev[m]; }
    const zs = (a) => { const m = mean(a), s = sd(a); return a.map((v) => (v - m) / s); };

    // ---------------------------------------------------------------- 공식 모음
    const FUNCS = [], BY_NAME = new Map();
    // def(영문 이름, 한글 이름, 분류, 설명, 입력들, 결과 종류, 계산)
    // 입력: 's:이름'(자료) 'n:이름=기본값'(숫자) 't:이름=기본값'(글자·날짜) 뒤에 ?를 붙이면 생략 가능, 's*:이름'은 자료 여러 개
    function def(id, ko, cat, desc, params, out, fn) {
        const ps = params.map((p) => { const m = p.match(/^(s\*|s|n|t):([^=?]+)(\?)?(?:=(.*))?$/); return { type: m[1], name: m[2], optional: !!m[3] || m[4] != null, def: m[4] == null ? undefined : m[1] === 'n' ? Number(m[4]) : m[4] }; });
        const f = { id, ko, cat, desc, params: ps, out, fn };
        FUNCS.push(f); BY_NAME.set(id, f); BY_NAME.set(ko, f);
    }
    const S = (f) => (s) => f(vals(s));  // 자료 하나 → 숫자

    const C1 = '기술통계';
    def('count', '개수', C1, '값이 있는 칸의 수', ['s:자료'], 'num', S((a) => a.length));
    def('sum', '합', C1, '모든 값의 합', ['s:자료'], 'num', S(sum));
    def('mean', '평균', C1, '산술평균', ['s:자료'], 'num', S(mean));
    def('gmean', '기하평균', C1, '기하평균 (값이 모두 0보다 커야 한다)', ['s:자료'], 'num', S((a) => Math.exp(mean(a.map(Math.log)))));
    def('hmean', '조화평균', C1, '조화평균', ['s:자료'], 'num', S((a) => a.length / sum(a.map((v) => 1 / v))));
    def('wmean', '가중평균', C1, '가중치 자료로 가중한 평균', ['s:자료', 's:가중치'], 'num', (x, w) => { const [a, b] = pairs(x, w); return sum(a.map((v, i) => v * b[i])) / sum(b); });
    def('tmean', '절사평균', C1, '양쪽 끝의 일정 비율을 빼고 낸 평균', ['s:자료', 'n:비율=0.1'], 'num', (s, p) => { const a = sorted(vals(s)), k = Math.floor(a.length * p); return mean(a.slice(k, a.length - k)); });
    def('median', '중앙값', C1, '가운데 값', ['s:자료'], 'num', S((a) => quantile(a, 0.5)));
    def('mode', '최빈값', C1, '가장 자주 나온 값', ['s:자료'], 'num', S((a) => { const c = new Map(); let best = NaN, top = 0; a.forEach((v) => { const n = (c.get(v) || 0) + 1; c.set(v, n); if (n > top) { top = n; best = v; } }); return best; }));
    def('min', '최소', C1, '가장 작은 값', ['s:자료'], 'num', S((a) => Math.min(...a)));
    def('max', '최대', C1, '가장 큰 값', ['s:자료'], 'num', S((a) => Math.max(...a)));
    def('range', '범위', C1, '최대 − 최소', ['s:자료'], 'num', S((a) => Math.max(...a) - Math.min(...a)));
    def('var', '분산', C1, '표본분산 (모집단=1이면 모분산)', ['s:자료', 'n:모집단=0'], 'num', (s, pop) => variance(vals(s), !!pop));
    def('std', '표준편차', C1, '표본 표준편차 (모집단=1이면 모표준편차)', ['s:자료', 'n:모집단=0'], 'num', (s, pop) => sd(vals(s), !!pop));
    def('cv', '변동계수', C1, '표준편차 ÷ 평균', ['s:자료'], 'num', S((a) => sd(a) / mean(a)));
    def('mad', '평균절대편차', C1, '평균에서 떨어진 거리의 평균', ['s:자료'], 'num', S((a) => { const m = mean(a); return mean(a.map((v) => Math.abs(v - m))); }));
    def('quantile', '분위수', C1, '아래에서부터 q 비율 위치의 값 (0.5면 중앙값)', ['s:자료', 'n:q=0.5'], 'num', (s, q) => quantile(vals(s), q));
    def('iqr', '사분위범위', C1, '75% 값 − 25% 값', ['s:자료'], 'num', S((a) => quantile(a, 0.75) - quantile(a, 0.25)));
    def('skew', '왜도', C1, '분포가 한쪽으로 치우친 정도', ['s:자료'], 'num', S((a) => { const n = a.length, m = mean(a), s = sd(a); return n / ((n - 1) * (n - 2)) * sum(a.map((v) => ((v - m) / s) ** 3)); }));
    def('kurt', '첨도', C1, '꼬리가 두꺼운 정도 (정규분포가 0)', ['s:자료'], 'num', S((a) => { const n = a.length, m = mean(a), s = sd(a); return n * (n + 1) / ((n - 1) * (n - 2) * (n - 3)) * sum(a.map((v) => ((v - m) / s) ** 4)) - 3 * (n - 1) ** 2 / ((n - 2) * (n - 3)); }));
    def('sem', '표준오차', C1, '평균의 표준오차', ['s:자료'], 'num', S((a) => sd(a) / Math.sqrt(a.length)));
    def('first', '첫값', C1, '처음 값', ['s:자료'], 'num', S((a) => a[0]));
    def('last', '끝값', C1, '마지막 값', ['s:자료'], 'num', S((a) => a[a.length - 1]));

    const C2 = '변환';
    def('diff', '차분', C2, 'n칸 전 값과의 차이', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => a - b));
    def('pct', '변화율', C2, 'n칸 전 대비 변화율 (%)', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => (b !== 0 ? (a / b - 1) * 100 : NaN)));
    def('logret', '로그수익률', C2, 'n칸 전 대비 로그 변화 (%)', ['s:자료', 'n:칸=1'], 'series', (s, n) => shiftCalc(s, n, (a, b) => (a > 0 && b > 0 ? Math.log(a / b) * 100 : NaN)));
    def('cumsum', '누적합', C2, '처음부터 더해 간 값', ['s:자료'], 'series', (s) => { let t = 0; return map(s, (v) => (t += v)); });
    def('cumprod', '누적곱', C2, '처음부터 곱해 간 값', ['s:자료'], 'series', (s) => { let t = 1; return map(s, (v) => (t *= v)); });
    def('rebase', '기준100', C2, '기준일의 값을 100(또는 지정값)으로 맞춘다. 기준일을 비우면 처음 값', ['s:자료', 't:기준일?', 'n:기준값=100'], 'series', (s, d, base) => {
        const i = d ? indexAt(s, toDay(d)) : s.v.findIndex(ok); if (i < 0 || !ok(s.v[i]) || s.v[i] === 0) throw new Error('기준일에 값이 없습니다'); const b = s.v[i]; return map(s, (v) => v / b * base); });
    def('since', '기준일대비', C2, '기준일의 값과의 차이 (기준일이 0이 된다). 기준일을 비우면 처음 값', ['s:자료', 't:기준일?'], 'series', (s, d) => {
        const i = d ? indexAt(s, toDay(d)) : s.v.findIndex(ok); if (i < 0 || !ok(s.v[i])) throw new Error('기준일에 값이 없습니다'); const b = s.v[i]; return map(s, (v) => v - b); });
    def('zscore', '표준화', C2, '(값 − 평균) ÷ 표준편차', ['s:자료'], 'series', (s) => { const a = vals(s), m = mean(a), d = sd(a); return map(s, (v) => (v - m) / d); });
    def('minmax', '정규화', C2, '최소를 0, 최대를 1로', ['s:자료'], 'series', (s) => { const a = vals(s), lo = Math.min(...a), hi = Math.max(...a); return map(s, (v) => (v - lo) / (hi - lo)); });
    def('rank', '순위', C2, '작은 값부터 매긴 순위', ['s:자료'], 'series', (s) => { const idx = s.v.map((v, i) => i).filter((i) => ok(s.v[i])), r = ranks(idx.map((i) => s.v[i])), out = s.v.map(() => NaN); idx.forEach((i, k) => { out[i] = r[k]; }); return mk(s.t, out, s); });
    def('pctrank', '백분위순위', C2, '전체에서 몇 % 위치인지 (0~100)', ['s:자료'], 'series', (s) => { const a = sorted(vals(s)); return map(s, (v) => { let lo = 0, hi = a.length; while (lo < hi) { const m = (lo + hi) >> 1; if (a[m] <= v) lo = m + 1; else hi = m; } return lo / a.length * 100; }); });
    def('log', '로그', C2, '자연로그', ['s:자료'], 'series', (s) => map(s, (v) => (v > 0 ? Math.log(v) : NaN)));
    def('exp', '지수', C2, 'e의 거듭제곱', ['s:자료'], 'series', (s) => map(s, Math.exp));
    def('sqrt', '제곱근', C2, '제곱근', ['s:자료'], 'series', (s) => map(s, (v) => (v >= 0 ? Math.sqrt(v) : NaN)));
    def('abs', '절댓값', C2, '절댓값', ['s:자료'], 'series', (s) => map(s, Math.abs));
    def('lag', '시차', C2, 'n칸 늦춘다 (n칸 전의 값을 오늘 자리에). 음수면 앞당긴다', ['s:자료', 'n:칸=1'], 'series', (s, n) => { n = Math.round(n); return mk(s.t, s.v.map((_, i) => (i - n >= 0 && i - n < s.v.length ? s.v[i - n] : NaN)), s); });
    def('shift', '날짜이동', C2, '날짜를 통째로 며칠 옮긴다 (양수면 뒤로)', ['s:자료', 'n:일수'], 'series', (s, n) => mk(s.t.map((d) => d + Math.round(n)), s.v.slice(), s));
    def('slice', '구간', C2, '시작일부터 끝일까지만 남긴다', ['s:자료', 't:시작?', 't:끝?'], 'series', (s, a, b) => { const lo = a ? toDay(a) : -Infinity, hi = b ? toDay(b) : Infinity, keep = s.t.map((d, i) => i).filter((i) => s.t[i] >= lo && s.t[i] <= hi); const o = mk(keep.map((i) => s.t[i]), keep.map((i) => s.v[i]), s); ['o', 'h', 'l'].forEach((k) => { if (s[k]) o[k] = keep.map((i) => s[k][i]); }); return o; });
    def('clip', '자르기', C2, '아래·위 한계를 넘는 값을 한계값으로', ['s:자료', 'n:아래', 'n:위'], 'series', (s, lo, hi) => map(s, (v) => Math.min(hi, Math.max(lo, v))));
    def('winsor', '이상값자르기', C2, '양쪽 끝 p 비율의 값을 그 경계값으로', ['s:자료', 'n:p=0.01'], 'series', (s, p) => { const a = vals(s), lo = quantile(a, p), hi = quantile(a, 1 - p); return map(s, (v) => Math.min(hi, Math.max(lo, v))); });
    def('fill', '빈값채우기', C2, '빈칸을 바로 앞의 값으로', ['s:자료'], 'series', (s) => { let lastv = NaN; return mk(s.t, s.v.map((v) => (ok(v) ? (lastv = v) : lastv)), s); });
    def('resample', '주기변환', C2, "주기를 바꾼다: 'W' 주, 'M' 월, 'Q' 분기, 'A' 연. 방법: 'last' 마지막, 'mean' 평균, 'sum' 합, 'first', 'max', 'min'", ['s:자료', 't:주기=M', 't:방법=last'], 'series', (s, to, how) => resample(s, String(to).toUpperCase(), how));
    def('yoy', '전년비', C2, '1년 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 365));
    def('qoq', '전분기비', C2, '3개월 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 91));
    def('mom', '전월비', C2, '1개월 전 대비 변화율 (%)', ['s:자료'], 'series', (s) => agoChange(s, 30));
    def('if', '조건', C2, '조건이 참(0이 아님)이면 앞의 값, 아니면 뒤의 값', ['s:조건', 's:참일때', 's:거짓일때'], 'series', null);  // 계산은 아래 call()에서 따로 한다
    def('high', '고가', C2, '봉 자료의 고가', ['s:자료'], 'series', (s) => mk(s.t, (s.h || s.v).slice(), s));
    def('low', '저가', C2, '봉 자료의 저가', ['s:자료'], 'series', (s) => mk(s.t, (s.l || s.v).slice(), s));
    def('open', '시가', C2, '봉 자료의 시가', ['s:자료'], 'series', (s) => mk(s.t, (s.o || s.v).slice(), s));

    const C3 = '이동·누적 계산';
    def('sma', '이동평균', C3, '최근 n개의 평균', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, mean));
    def('ema', '지수이동평균', C3, '최근 값에 더 큰 비중을 둔 평균', ['s:자료', 'n:창=20'], 'series', (s, n) => { const k = 2 / (n + 1); let e = NaN; return map(s, (v) => (e = ok(e) ? v * k + e * (1 - k) : v)); });
    def('wma', '가중이동평균', C3, '최근일수록 비중이 선형으로 커지는 평균', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => sum(w.map((v, i) => v * (i + 1))) / (w.length * (w.length + 1) / 2)));
    def('rmedian', '이동중앙값', C3, '최근 n개의 중앙값', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => quantile(w, 0.5)));
    def('rstd', '이동표준편차', C3, '최근 n개의 표준편차', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => sd(w)));
    def('rvar', '이동분산', C3, '최근 n개의 분산', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => variance(w)));
    def('rmin', '이동최소', C3, '최근 n개 중 최소', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => Math.min(...w)));
    def('rmax', '이동최대', C3, '최근 n개 중 최대', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => Math.max(...w)));
    def('rsum', '이동합', C3, '최근 n개의 합', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, sum));
    def('rquantile', '이동분위수', C3, '최근 n개에서의 분위수', ['s:자료', 'n:창=60', 'n:q=0.5'], 'series', (s, n, q) => roll(s, n, (w) => quantile(w, q)));
    def('rz', '이동z점수', C3, '최근 n개 기준으로 표준화한 값', ['s:자료', 'n:창=60'], 'series', (s, n) => roll(s, n, (w) => (w[w.length - 1] - mean(w)) / sd(w)));
    def('rcorr', '이동상관', C3, '최근 n개로 계산한 두 자료의 상관계수', ['s:자료1', 's:자료2', 'n:창=60'], 'series', (a, b, n) => roll2(a, b, n, (x, y) => pearson(x, y)));
    def('rcov', '이동공분산', C3, '최근 n개로 계산한 공분산', ['s:자료1', 's:자료2', 'n:창=60'], 'series', (a, b, n) => roll2(a, b, n, covar));
    def('rbeta', '이동베타', C3, '최근 n개로 계산한 베타 (대상을 기준 자료로 회귀한 기울기)', ['s:대상', 's:기준', 'n:창=60'], 'series', (a, b, n) => roll2(a, b, n, (y, x) => covar(x, y) / variance(x)));
    def('rslope', '이동기울기', C3, '최근 n개에 직선을 맞춘 기울기 (한 칸당 변화)', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => slopeOf(w)));
    def('rr2', '이동결정계수', C3, '최근 n개에 맞춘 직선의 설명력', ['s:자료', 'n:창=20'], 'series', (s, n) => roll(s, n, (w) => ols(w, [w.map((_, i) => i)]).r2));
    def('cummax', '누적최대', C3, '처음부터 지금까지의 최대', ['s:자료'], 'series', (s) => { let m = -Infinity; return map(s, (v) => (m = Math.max(m, v))); });
    def('cummin', '누적최소', C3, '처음부터 지금까지의 최소', ['s:자료'], 'series', (s) => { let m = Infinity; return map(s, (v) => (m = Math.min(m, v))); });
    def('cummean', '누적평균', C3, '처음부터 지금까지의 평균', ['s:자료'], 'series', (s) => { let t = 0, n = 0; return map(s, (v) => (t += v) / ++n); });
    def('drawdown', '낙폭', C3, '직전 최고점 대비 하락률 (%)', ['s:자료'], 'series', (s) => { let m = -Infinity; return map(s, (v) => { m = Math.max(m, v); return (v / m - 1) * 100; }); });

    const C4 = '관계';
    def('corr', '상관', C4, '피어슨 상관계수 (−1~1)', ['s:자료1', 's:자료2'], 'num', (a, b) => pearson(...pairs(a, b)));
    def('corrp', '상관유의확률', C4, '상관계수가 우연일 확률 (작을수록 유의)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); return corrP(pearson(x, y), x.length); });
    def('spearman', '스피어만', C4, '순위로 계산한 상관계수', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); return pearson(ranks(x), ranks(y)); });
    def('kendall', '켄달', C4, '켄달의 타우 (순서가 같은 쌍과 다른 쌍의 비율)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); if (x.length > 3000) throw new Error('켄달은 3,000쌍까지만 계산합니다 (구간을 좁히거나 주기를 바꾸세요)'); return kendall(x, y); });
    def('cov', '공분산', C4, '두 자료의 공분산', ['s:자료1', 's:자료2'], 'num', (a, b) => covar(...pairs(a, b)));
    def('pcorr', '편상관', C4, '셋째 자료의 영향을 뺀 상관계수', ['s:자료1', 's:자료2', 's:통제'], 'num', (a, b, c) => { const rab = pearson(...pairs(a, b)), rac = pearson(...pairs(a, c)), rbc = pearson(...pairs(b, c)); return (rab - rac * rbc) / Math.sqrt((1 - rac * rac) * (1 - rbc * rbc)); });
    def('ccf', '시차상관', C4, '시차를 바꿔 가며 낸 상관계수 표. 시차가 +면 둘째 자료가 그만큼 앞선다', ['s:자료1', 's:자료2', 'n:최대시차=12'], 'table', (a, b, n) => table(['시차', '상관계수', '쌍의 수'], ccfRows(a, b, Math.round(n)), '시차별 상관'));
    def('bestlag', '최적시차', C4, '상관계수가 가장 큰 시차 (+면 둘째 자료가 앞선다)', ['s:자료1', 's:자료2', 'n:최대시차=12'], 'num', (a, b, n) => ccfRows(a, b, Math.round(n)).filter((r) => ok(r[1])).sort((p, q) => q[1] - p[1])[0][0]);
    def('acf', '자기상관', C4, '자기 자신의 과거 값과의 상관계수 표', ['s:자료', 'n:최대시차=12'], 'table', (s, n) => { const a = vals(s); return table(['시차', '자기상관'], Array.from({ length: Math.round(n) }, (_, k) => [k + 1, pearson(a.slice(k + 1), a.slice(0, a.length - k - 1))]), '자기상관'); });
    def('corrmat', '상관행렬', C4, '여러 자료 사이의 상관계수 표', ['s*:자료들'], 'table', (...list) => table([''].concat(list.map((s, i) => s.name || `자료${i + 1}`)), list.map((a, i) => [a.name || `자료${i + 1}`].concat(list.map((b) => pearson(...pairs(a, b))))), '상관 행렬'));
    def('dist', '거리', C4, '표준화한 두 곡선 사이의 평균 거리 (작을수록 닮았다)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b), zx = zs(x), zy = zs(y); return Math.sqrt(mean(zx.map((v, i) => (v - zy[i]) ** 2))); });
    def('dtw', 'DTW거리', C4, '시간을 늘이고 줄여 맞춘 두 곡선의 거리 (표준화 후, 한 칸당. 작을수록 닮았다)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const x = zs(vals(a)), y = zs(vals(b)); if (x.length * y.length > 4e6) throw new Error('DTW는 자료가 너무 길면 계산하지 않습니다 (구간을 좁히세요)'); return dtw(x, y) / (x.length + y.length); });

    const C5 = '회귀·추세';
    const regress = (y, xs) => { const cols = [y.v].concat(xs.map((x) => alignTo(y, x))), keep = y.v.map((_, i) => i).filter((i) => cols.every((c) => ok(c[i]))); return { r: ols(keep.map((i) => cols[0][i]), cols.slice(1).map((c) => keep.map((i) => c[i]))), keep }; };
    def('slope', '기울기', C5, '자료 하나면 한 칸당 변화(시간에 대한 직선 기울기), 둘이면 첫째를 둘째로 회귀한 기울기', ['s:자료', 's:설명변수?'], 'num', (y, x) => (x ? regress(y, [x]).r.beta[1] : slopeOf(vals(y))));
    def('intercept', '절편', C5, '회귀 직선의 절편', ['s:자료', 's:설명변수?'], 'num', (y, x) => (x ? regress(y, [x]).r.beta[0] : ols(vals(y), [vals(y).map((_, i) => i)]).beta[0]));
    def('r2', '결정계수', C5, '직선이 설명하는 비율 (0~1)', ['s:자료', 's:설명변수?'], 'num', (y, x) => (x ? regress(y, [x]).r.r2 : ols(vals(y), [vals(y).map((_, i) => i)]).r2));
    def('linreg', '선형회귀', C5, '첫 자료를 나머지 자료들로 회귀한 결과 표 (계수, 표준오차, t값, 유의확률)', ['s:대상', 's*:설명변수들'], 'table', (y, ...xs) => {
        const { r } = regress(y, xs), names = ['절편'].concat(xs.map((x, i) => x.name || `설명변수${i + 1}`));
        return table(['항', '계수', '표준오차', 't값', '유의확률'], names.map((n, i) => [n, r.beta[i], r.se[i], r.t[i], r.p[i]]).concat([['결정계수', r.r2, '', '', ''], ['관측 수', r.n, '', '', '']]), '선형회귀'); });
    def('trend', '추세선', C5, '시간에 대해 맞춘 직선', ['s:자료'], 'series', (s) => { const idx = s.v.map((_, i) => i).filter((i) => ok(s.v[i])), r = ols(idx.map((i) => s.v[i]), [idx.map((_, k) => k)]), out = s.v.map(() => NaN); idx.forEach((i, k) => { out[i] = r.fit[k]; }); return mk(s.t, out, s); });
    def('polyfit', '다항계수', C5, '시간(0,1,2…)에 대한 다항식 계수 표. 차수 2면 a + b·t + c·t²', ['s:자료', 'n:차수=2'], 'table', (s, deg) => { const a = vals(s), r = ols(a, polyX(a.length, Math.round(deg))); return table(['항', '계수'], r.beta.map((b, i) => [i === 0 ? '상수' : `t^${i}`, b]).concat([['결정계수', r.r2]]), '다항식 맞춤'); });
    def('polytrend', '다항추세', C5, '시간에 대해 맞춘 다항식 곡선', ['s:자료', 'n:차수=2'], 'series', (s, deg) => { const idx = s.v.map((_, i) => i).filter((i) => ok(s.v[i])), r = ols(idx.map((i) => s.v[i]), polyX(idx.length, Math.round(deg))), out = s.v.map(() => NaN); idx.forEach((i, k) => { out[i] = r.fit[k]; }); return mk(s.t, out, s); });
    def('resid', '잔차', C5, '회귀 직선에서 벗어난 값 (첫 자료 − 둘째 자료로 설명되는 부분)', ['s:대상', 's:설명변수'], 'series', (y, x) => { const { r, keep } = regress(y, [x]), out = y.v.map(() => NaN); keep.forEach((i, k) => { out[i] = r.resid[k]; }); return mk(y.t, out, y); });
    def('detrend', '추세제거', C5, '직선 추세를 뺀 값', ['s:자료'], 'series', (s) => { const idx = s.v.map((_, i) => i).filter((i) => ok(s.v[i])), r = ols(idx.map((i) => s.v[i]), [idx.map((_, k) => k)]), out = s.v.map(() => NaN); idx.forEach((i, k) => { out[i] = r.resid[k]; }); return mk(s.t, out, s); });
    def('accel', '가속도', C5, '2차 곡선을 맞췄을 때 기울기가 한 칸마다 늘어나는 양 (2c)', ['s:자료'], 'num', (s) => { const a = vals(s); return 2 * ols(a, polyX(a.length, 2)).beta[2]; });
    def('wslope', '가중기울기', C5, '가중치를 준 직선 기울기 (한 칸당 변화)', ['s:자료', 's:가중치'], 'num', (s, w) => { const [y, ws] = pairs(s, w); return slopeOf(y, null, ws); });
    def('wcorr', '가중상관', C5, '가중치를 준 피어슨 상관계수', ['s:자료1', 's:자료2', 's:가중치'], 'num', (a, b, w) => { const bv = alignTo(a, b), wv = alignTo(a, w), x = [], y = [], ws = []; a.v.forEach((v, i) => { if (ok(v) && ok(bv[i]) && ok(wv[i])) { x.push(v); y.push(bv[i]); ws.push(wv[i]); } }); return pearson(x, y, ws); });
    def('theilsen', '강건기울기', C5, '이상값에 덜 흔들리는 기울기 (모든 두 점 기울기의 중앙값)', ['s:자료'], 'num', (s) => { const a = vals(s); if (a.length > 1500) throw new Error('강건기울기는 1,500칸까지만 계산합니다'); const sl = []; for (let i = 0; i < a.length; i++) for (let j = i + 1; j < a.length; j++) sl.push((a[j] - a[i]) / (j - i)); return quantile(sl, 0.5); });
    def('reachslope', '기울기도달시점', C5, '지금의 가속이 이어질 때, 평균 기울기가 목표 기울기에 닿기까지 남은 칸 수', ['s:자료', 'n:목표기울기'], 'num', (s, target) => { const a = vals(s), b = slopeOf(a), acc = 2 * ols(a, polyX(a.length, 2)).beta[2]; return (target - b) / acc; });
    def('reachlevel', '수준도달시점', C5, '맞춘 추세(차수 1 직선, 2 곡선)를 연장할 때, 값이 목표 수준에 닿기까지 남은 칸 수 (닿지 않으면 빈값)', ['s:자료', 'n:목표값', 'n:차수=1'], 'num', (s, target, deg) => {
        const a = vals(s), r = ols(a, polyX(a.length, Math.round(deg) === 2 ? 2 : 1)), t0 = a.length - 1, [c0, c1, c2] = [r.beta[0] - target, r.beta[1], r.beta[2] || 0];
        const roots = c2 ? (c1 * c1 - 4 * c2 * c0 >= 0 ? [(-c1 + Math.sqrt(c1 * c1 - 4 * c2 * c0)) / (2 * c2), (-c1 - Math.sqrt(c1 * c1 - 4 * c2 * c0)) / (2 * c2)] : []) : [-c0 / c1];
        const ahead = roots.map((t) => t - t0).filter((h) => h >= 0).sort((p, q) => p - q); return ahead.length ? ahead[0] : NaN; });

    // ---------------------------------------------------------------- 식 계산
    const OPS = { '+': (a, b) => a + b, '-': (a, b) => a - b, '*': (a, b) => a * b, '/': (a, b) => (b !== 0 ? a / b : NaN), '%': (a, b) => a % b, '^': Math.pow,
        '<': (a, b) => +(a < b), '>': (a, b) => +(a > b), '<=': (a, b) => +(a <= b), '>=': (a, b) => +(a >= b), '==': (a, b) => +(a === b), '!=': (a, b) => +(a !== b), '&&': (a, b) => +(!!a && !!b), '||': (a, b) => +(!!a || !!b) };
    function elementwise(a, b, f) {
        if (isTable(a) || isTable(b)) throw new Error('표는 사칙연산에 쓸 수 없습니다');
        if (isSeries(a) && isSeries(b)) { const bv = alignTo(a, b); return mk(a.t, a.v.map((v, i) => (ok(v) && ok(bv[i]) ? f(v, bv[i]) : NaN)), a); }
        if (isSeries(a)) return map(a, (v) => f(v, b));
        if (isSeries(b)) return map(b, (v) => f(a, v));
        return f(a, b);
    }
    // env: { vars: Map(이름 → 값), fns: Map(이름 → parseDefinition 결과) }
    function evaluate(node, env, depth) {
        depth = depth || 0;
        if (depth > 40) throw new Error('공식이 자기 자신을 끝없이 부르고 있습니다');
        if (node.k === 'num' || node.k === 'str') return node.v;
        if (node.k === 'var') { if (env.vars.has(node.name)) return env.vars.get(node.name); if (node.name === 'pi') return Math.PI; throw new Error(`"${node.name}"이라는 자료가 없습니다`); }
        if (node.k === 'un') { const a = evaluate(node.a, env, depth); return elementwise(a, 0, node.op === '-' ? (v) => -v : (v) => +!v); }
        if (node.k === 'bin') return elementwise(evaluate(node.a, env, depth), evaluate(node.b, env, depth), OPS[node.op]);
        const user = env.fns && env.fns.get(node.name);
        if (user) {
            if (node.args.length !== user.params.length) throw new Error(`"${user.name}"에는 입력이 ${user.params.length}개 필요합니다`);
            const vars = new Map(env.vars); user.params.forEach((p, i) => vars.set(p, evaluate(node.args[i], env, depth)));
            return evaluate(user.ast, { vars, fns: env.fns }, depth + 1);
        }
        const f = BY_NAME.get(node.name);
        if (!f) throw new Error(`"${node.name}"이라는 공식이 없습니다`);
        const given = node.args.map((a) => evaluate(a, env, depth));
        Object.keys(node.named).forEach((name) => { const i = f.params.findIndex((p) => p.name === name); if (i < 0) throw new Error(`"${f.ko}"에는 "${name}"이라는 입력이 없습니다`); given[i] = evaluate(node.named[name], env, depth); });
        const args = [];
        f.params.forEach((p, i) => {
            if (p.type === 's*') { const rest = given.slice(i); if (!rest.length || !rest.every(isSeries)) throw new Error(`"${f.ko}"의 "${p.name}"에는 자료를 하나 이상 넣어야 합니다`); args.push(...rest); return; }
            let v = given[i];
            if (v === undefined) { if (!p.optional) throw new Error(`"${f.ko}"에 "${p.name}" 입력이 빠졌습니다`); v = p.def; }
            if (p.type === 's' && v !== undefined && !isSeries(v)) { if (f.id === 'if' && typeof v === 'number') { args.push(v); return; } throw new Error(`"${f.ko}"의 "${p.name}"에는 자료를 넣어야 합니다`); }
            if (p.type === 'n' && v !== undefined && typeof v !== 'number') throw new Error(`"${f.ko}"의 "${p.name}"에는 숫자를 넣어야 합니다`);
            args.push(v);
        });
        if (f.id === 'if') { const [c, a, b] = args; if (!isSeries(c)) return c ? a : b; const pick = (x, i) => (isSeries(x) ? alignTo(c, x)[i] : x); return mk(c.t, c.v.map((v, i) => (ok(v) ? (v ? pick(a, i) : pick(b, i)) : NaN)), c); }
        const out = f.fn(...args);
        if (typeof out === 'number' && !isFinite(out)) return NaN;
        return out;
    }
    const run = (text, env) => evaluate(parse(text), env);

    // def와 안쪽 도구들도 내보낸다: lab_formula2.js(검정·시계열·성과·기술지표·채권 공식, 2026-10-11)가 여기에 공식을 더한다
    const api = { parse, parseDefinition, evaluate, run, FUNCS, BY_NAME, def, isSeries, isTable, alignTo, toDay, dayText, freqOf, PER_YEAR, indexAt,
        stats: { mean, sd, variance, quantile, pearson, ols, tcdf, slopeOf, polyX, ranks, sum, covar, betainc, lgamma, corrP },
        tools: { ok, mk, map, roll, roll2, shiftCalc, pairs, vals, table, resample, agoChange, sorted, zs } };
    if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.LabFormula = api;
})(typeof window !== 'undefined' ? window : globalThis);
