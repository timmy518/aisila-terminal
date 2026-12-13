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
