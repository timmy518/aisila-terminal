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
