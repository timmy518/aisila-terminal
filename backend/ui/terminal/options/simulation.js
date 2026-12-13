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
        const end = legs.length ? Math.min(...legs.map((l) => d.expiries[l.exp].dte)) : 30;  // 가장 먼저 오는 만기까지를 본다
        const slider = $('sim-day');
        slider.max = Math.max(1, Math.floor(end)); sim.day = Math.min(sim.day, Number(slider.max)); slider.value = sim.day;
        $('sim-day-label').textContent = sim.day === 0 ? '오늘' : `${sim.day}일 뒤`;
        const xs = [], atEnd = [], atDay = [];
        for (let i = 0; i <= 120; i++) { const X = S * (0.7 + i * 0.005); xs.push(X); atEnd.push(simPnl(X, end)); atDay.push(simPnl(X, sim.day)); }
        // 손익분기·최대 손익은 더 넓은 범위에서 찾는다
        const wide = []; for (let i = 0; i <= 600; i++) { const X = S * i * 0.005; wide.push([X, simPnl(X, end)]); }
        const even = [];
        for (let i = 1; i < wide.length; i++) if ((wide[i - 1][1] < 0) !== (wide[i][1] < 0)) even.push(wide[i - 1][0] + (wide[i][0] - wide[i - 1][0]) * (0 - wide[i - 1][1]) / (wide[i][1] - wide[i - 1][1]));
        const slope = simPnl(S * 5, end) - simPnl(S * 4.9, end), values = wide.map((p) => p[1]), hi = Math.max(...values), lo = Math.min(...values);
        const cost = sim.legs.reduce((t, l) => t + l.q * (l.kind === 'S' ? 1 : 100) * simEntry(l), 0);
        // 수익 확률: 만기 주가가 로그정규분포(등가격 IV)를 따른다고 볼 때 손익이 0보다 클 확률
        const atm = legs.length ? optAtm(d.expiries[legs[0].exp], S) : null, iv = atm && atm.iv ? atm.iv : 0.3, T = Math.max(end, 0.5) / 365;
        let pop = 0;
        for (let z = -4; z <= 4; z += 0.05) if (simPnl(S * Math.exp((RATE - iv * iv / 2) * T + iv * Math.sqrt(T) * z), end) > 0) pop += normPdf(z) * 0.05;
        const money = (v) => (v < 0 ? '−$' : '$') + big(Math.abs(v));
        $('sim-stats').innerHTML = kvCell(cost >= 0 ? '순비용 (지불)' : '순수취 (받음)', money(Math.abs(cost))) + kvCell('최대 이익', slope > 1e-6 ? '제한 없음' : money(hi), 'up') + kvCell('최대 손실', slope < -1e-6 ? '제한 없음' : money(lo), 'down')
            + kvCell('손익분기', even.length ? even.map((v) => usd(v)).join(' · ') : '없음') + kvCell('수익 확률 (추정)', `${Math.round(pop * 100)}%`) + kvCell('만기까지', `${Math.round(end)}일`);
        plot($('op-p1'), { xs, zero: true, xFmt: (v) => v.toFixed(0), tipX: (v) => `주가 ${usd(v)}`, yFmt: money, marks: [{ x: S, label: `현재가 ${usd(S)}`, color: '#ffffff' }].concat(even.map((v) => ({ x: v, label: usd(v), color: '#888' }))),
            series: [{ name: '만기 손익', color: 'var(--text-accent)', ys: atEnd, width: 2 }, { name: sim.day === 0 ? '오늘' : `${sim.day}일 뒤`, color: 'var(--text-blue)', ys: atDay }] });
    }

    bindSearch('op-q', 'op-suggest', (sym) => opLoad(sym));
    chips('op-range', [['10', '±10%'], ['20', '±20%'], ['40', '±40%'], ['all', '전체']], opWide, (v) => { opWide = v; store.set('opWide', v); if (opData) opRender(); });
    $('op-range').title = '그림과 체인에 보여줄 행사가 범위 (현재가 기준)';
    $('op-head').onclick = (ev) => { if (ev.target.closest('[data-opkeys]')) toggleSettings(true, 'optkeys'); };  // '열쇠 넣기' → 설정 창 옵션 자료 칸
    $('op-tabs').onclick = (ev) => { const btn = ev.target.closest('[data-v]'); if (btn) { opView = btn.dataset.v; store.set('opView', opView); opRender(); } };
    $('op-exp').onchange = (ev) => { opExp = Number(ev.target.value); if (opView === 'sim') simApply(sim.tpl); opRender(); };
