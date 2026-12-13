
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
