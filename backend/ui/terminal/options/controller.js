    let opSequence = 0;
    async function opLoad(sym) {
        const request = ++opSequence;
        if (sym && sym !== opSym) { opSym = sym; store.set('opSym', sym); opData = null; opExp = 0; sim.legs = []; }
        opErr = '';
        if (!opData) opRender();
        try {
            const data = await loadOptions(opSym);
            if (request !== opSequence) return;
            if (opData !== data) { opData = data; opExp = Math.min(opExp, data.expiries.length - 1); }
        } catch (err) {  // 새 서버는 까닭을 ' — ' 뒤에 붙인다. 붙지 않았으면 다시 켜기 전의 서버(CBOE 만 부름)
            if (request !== opSequence) return;
            const why = String(err.message || err);
            opData = null; opErr = `이 종목의 옵션 자료를 받지 못했습니다 — ${why}${why.includes(' — ') ? '' : ' · 서버를 다시 시작하면 새 출처(MarketData.app 등)로 받습니다'}`; console.warn(err);
        }
        opRender();
    }
    const opExpiry = () => opData.expiries[opExp];
    const opInRange = (strike) => opWide === 'all' || Math.abs(strike / opData.spot - 1) <= Number(opWide) / 100;

    function opRender() {
        $('op-tabs').innerHTML = OP_VIEWS.map(([id, label]) => `<button type="button" class="chip${id === opView ? ' on' : ''}" data-v="${id}">${label}</button>`).join('');
        const main = $('op-main'), d = opData;
        if (!d) { $('op-head').innerHTML = `<span>${esc(opSym)}</span>`; $('op-exp').innerHTML = ''; main.innerHTML = `<div class="empty">${opErr ? esc(opErr) : '옵션 체인을 불러오는 중...'}</div>`; return; }
        $('op-head').innerHTML = `<span>${esc(d.sym)}</span><b>${usd(d.spot)}</b><small title="${esc(optTip(d))}">${esc(optBasis(d))}${d.iv30 ? ` · IV30 ${d.iv30.toFixed(1)}%` : ''} · 만기 ${d.expiries.length}개${d.next ? ` · 다음 자료 ${optNextText(d.next)}` : ''}</small>${optWarn(d)}`;
        $('op-exp').innerHTML = d.expiries.map((e, i) => `<option value="${i}"${i === opExp ? ' selected' : ''}>${expLabel(e)}</option>`).join('');
        ({ summary: opSummary, expiry: opExpiryTable, strike: opStrike, skew: opSkew, term: opTerm, pain: opPain, gex: opGexView, greeks: opGreeks, flow: opFlow, chain: opChain, sim: opSim })[opView](main, d);
    }

