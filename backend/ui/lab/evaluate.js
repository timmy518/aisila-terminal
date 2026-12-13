    function compute() {
        values.clear(); errors.clear();
        const env = { vars: new Map(), fns: new Map() };
        ws.fns.forEach((text) => { try { const d = F.parseDefinition(text); env.fns.set(d.name, d); } catch (e) { /* 저장된 정의가 깨졌으면 건너뛴다 */ } });
        ws.items.forEach((it) => { if (it.kind === 'data' && data.has(it.key)) env.vars.set(it.var, { ...data.get(it.key), name: it.name }); });
        // 공식은 서로를 부를 수 있으므로, 계산되는 것부터 차례로 풀어 간다
        let todo = ws.items.filter((it) => it.kind === 'formula');
        for (let pass = 0; todo.length && pass <= ws.items.length; pass++) {
            const waiting = [];
            todo.forEach((it) => {
                try { const v = F.run(it.expr, env); if (F.isSeries(v)) v.name = it.name; values.set(it.id, v); env.vars.set(it.var, v); errors.delete(it.id); }
                catch (e) { errors.set(it.id, e.message); if (/이라는 자료가 없습니다/.test(e.message)) waiting.push(it); }
            });
            if (waiting.length === todo.length) break;
            todo = waiting;
        }
        return env;
    }
    function refresh() { compute(); renderItems(); renderBar(); redraw(); renderResults(); renderSide(); save(); }
