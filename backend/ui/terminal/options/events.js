    $('op-main').addEventListener('click', (ev) => {
        const set = ev.target.closest('[data-set]'), row = ev.target.closest('[data-exp]'), act = ev.target.closest('[data-sim]');
        if (set) { const [key, value] = set.dataset.set.split(':'); opSet[key] = value; opRender(); }
        else if (row) { opExp = Number(row.dataset.exp); opRender(); }
        else if (act) {
            const [what, i] = act.dataset.sim.split(':');
            if (what === 'add') sim.legs.push({ q: 1, kind: 'C', exp: opExp, strike: simNear(opExpiry(), opData.spot) }); else sim.legs.splice(Number(i), 1);
            opRender();
        }
    });
    $('op-main').addEventListener('change', (ev) => {
        const el = ev.target;
        if (el.id === 'sim-tpl') { simApply(el.value); opRender(); return; }
        if (el.dataset.leg === undefined) return;
        const leg = sim.legs[Number(el.dataset.leg)], f = el.dataset.f;
        if (f === 'side') leg.q = Math.abs(leg.q) * Number(el.value);
        else if (f === 'qty') leg.q = Math.sign(leg.q) * Math.max(1, Math.round(Number(el.value) || 1));
        else if (f === 'kind') { leg.kind = el.value; if (el.value === 'S') leg.q = Math.sign(leg.q) * 100; else { if (Math.abs(leg.q) === 100) leg.q = Math.sign(leg.q); leg.strike = simNear(opData.expiries[leg.exp], leg.strike || opData.spot); } }
        else if (f === 'exp') { leg.exp = Number(el.value); leg.strike = simNear(opData.expiries[leg.exp], leg.strike); }
        else if (f === 'strike') leg.strike = Number(el.value);
        opRender();
    });
    $('op-main').addEventListener('input', (ev) => { if (ev.target.id === 'sim-day') { sim.day = Number(ev.target.value); simDraw(); } });
