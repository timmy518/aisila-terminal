    function opSim(main, d) {
        if (!sim.legs.length || sim.legs.some((l) => l.exp >= d.expiries.length)) simApply(sim.tpl);
        const strikeSelect = (leg, i) => leg.kind === 'S' ? '' : `<select data-leg="${i}" data-f="exp">${d.expiries.map((e, j) => `<option value="${j}"${j === leg.exp ? ' selected' : ''}>${expLabel(e)}</option>`).join('')}</select>`
            + `<select data-leg="${i}" data-f="strike">${d.expiries[leg.exp].strikes.filter((k) => opInRange(k) || k === leg.strike).map((k) => `<option${k === leg.strike ? ' selected' : ''}>${k}</option>`).join('')}</select>`;
        main.innerHTML = `<div class="op-sim"><div class="op-leg"><small>전략</small><select id="sim-tpl">${Object.entries(SIM_TPL).map(([id, [label]]) => `<option value="${id}"${id === sim.tpl ? ' selected' : ''}>${label}</option>`).join('')}</select>`
            + `<button type="button" class="chip" data-sim="add">+ 다리 추가</button><small>전략을 고르면 선택한 만기(${expLabel(opExpiry())})로 채워집니다</small></div>`
            + sim.legs.map((leg, i) => `<div class="op-leg"><select data-leg="${i}" data-f="side"><option value="1"${leg.q > 0 ? ' selected' : ''}>매수</option><option value="-1"${leg.q < 0 ? ' selected' : ''}>매도</option></select>`
                + `<select data-leg="${i}" data-f="kind"><option value="C"${leg.kind === 'C' ? ' selected' : ''}>콜</option><option value="P"${leg.kind === 'P' ? ' selected' : ''}>풋</option><option value="S"${leg.kind === 'S' ? ' selected' : ''}>주식</option></select>`
                + strikeSelect(leg, i) + `<input type="number" min="1" step="1" value="${Math.abs(leg.q)}" data-leg="${i}" data-f="qty" aria-label="수량"><small>${leg.kind === 'S' ? '주' : '계약'} · 진입가 ${usd(simEntry(leg))}</small>`
                + `<button type="button" class="chip" data-sim="del:${i}">삭제</button></div>`).join('')
            + `<div class="op-leg"><small>날짜</small><input type="range" id="sim-day" min="0" max="1" step="1" value="0" style="width:220px"><small id="sim-day-label"></small></div></div>`
            + `<div class="kv" id="sim-stats"></div><div class="legend"><span><i style="background:var(--text-accent)"></i>만기 손익</span><span><i style="background:var(--text-blue)"></i>선택한 날의 손익(이론가)</span></div>`
            + `<div class="plot op-plot" id="op-p1"></div><div class="op-note">진입가는 매수·매도 호가의 중간값 · 만기 전 손익은 블랙-숄즈 이론가(금리 4%, 배당 없음, 지금 IV 유지)로 계산한 참고치 · 수수료 제외</div>`;
        simDraw();
    }
    function simDraw() {
        const d = opData, S = d.spot, legs = sim.legs.filter((l) => l.kind !== 'S');
        const end = setSimulationDay(d, legs);
        const {xs, atEnd, atDay} = simulationCurves(S, end);
        const {even, slope, hi, lo} = simulationBounds(S, end);
        const cost = sim.legs.reduce((t, l) => t + l.q * (l.kind === 'S' ? 1 : 100) * simEntry(l), 0);
        const pop = simulationProbability(d, legs, S, end);
        paintSimulation({S, end, cost, pop, xs, atEnd, atDay, even, slope, hi, lo});
    }

    bindSearch('op-q', 'op-suggest', (sym) => opLoad(sym));
    chips('op-range', [['10', '±10%'], ['20', '±20%'], ['40', '±40%'], ['all', '전체']], opWide, (v) => { opWide = v; store.set('opWide', v); if (opData) opRender(); });
    $('op-range').title = '그림과 체인에 보여줄 행사가 범위 (현재가 기준)';
    $('op-head').onclick = (ev) => { if (ev.target.closest('[data-opkeys]')) toggleSettings(true, 'optkeys'); };  // '열쇠 넣기' → 설정 창 옵션 자료 칸
    $('op-tabs').onclick = (ev) => { const btn = ev.target.closest('[data-v]'); if (btn) { opView = btn.dataset.v; store.set('opView', opView); opRender(); } };
    $('op-exp').onchange = (ev) => { opExp = Number(ev.target.value); if (opView === 'sim') simApply(sim.tpl); opRender(); };
