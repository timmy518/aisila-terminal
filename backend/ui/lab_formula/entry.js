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
/* @include lab_formula/tokenize.js */
/* @include lab_formula/parser.js */
/* @include lab_formula/series.js */
/* @include lab_formula/alignment.js */
/* @include lab_formula/statistics.js */
/* @include lab_formula/ranks.js */
/* @include lab_formula/regression.js */
/* @include lab_formula/distributions.js */
/* @include lab_formula/windows.js */
/* @include lab_formula/resampling.js */
/* @include lab_formula/registry.js */
/* @include lab_formula/descriptive.js */
/* @include lab_formula/transforms.js */
/* @include lab_formula/rolling.js */
/* @include lab_formula/correlation.js */
/* @include lab_formula/trend.js */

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
