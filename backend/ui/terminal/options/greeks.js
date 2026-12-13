    function opPain(main, d) {
        const e = opExpiry(), pain = optMaxPain(e), keep = e.strikes.map((k, i) => [k, pain.pay[i]]).filter(([k]) => opInRange(k));
        opStrikePlot(main, d, `<span><i style="background:${C_CALL}"></i>콜 매수자가 받는 돈</span><span><i style="background:${C_PUT}"></i>풋 매수자가 받는 돈</span>`, keep.map(([k]) => k),
            [{ type: 'bar', name: '콜', color: C_CALL, ys: keep.map(([, p]) => p[0]) }, { type: 'bar', name: '풋', color: C_PUT, ys: keep.map(([, p]) => p[1]) }],
            [{ x: pain.strike, label: `맥스 페인 ${usd(pain.strike)}`, color: 'var(--text-accent)' }], `${expLabel(e)} 만기 · 만기 가격이 그 행사가일 때 옵션 매수자들이 받는 금액. 합이 가장 작은 곳이 맥스 페인`,
            '', { yFmt: (v) => '$' + big(v) });
    }
    function opGexView(main, d) {
        const gex = optGex(opSet.scope === 'all' ? d.expiries : [opExpiry()], d.spot), strikes = gex.strikes.filter(opInRange);
        const cards = `<div class="kv">${kvCell('Net GEX (1% 당)', (gex.net < 0 ? '−$' : '$') + big(Math.abs(gex.net)), tone(gex.net))}${kvCell('콜 월', usd(gex.callWall))}${kvCell('풋 월', usd(gex.putWall))}${kvCell('감마 플립', gex.flip ? usd(gex.flip) : '범위 밖')}</div>`;
        opStrikePlot(main, d, `${opScopeChips()}<span><i style="background:${C_CALL}"></i>양(+) 감마</span><span><i style="background:${C_PUT}"></i>음(−) 감마</span>`, strikes,
            [{ type: 'bar', name: '감마 노출', color: (v) => v >= 0 ? C_CALL : C_PUT, ys: strikes.map((k) => gex.by.get(k)) }],
            [{ x: gex.flip, label: '플립', color: 'var(--text-accent)' }], '주가 1% 변동 시 딜러 헤지 금액 추정 · 딜러가 콜은 매수, 풋은 매도했다고 가정 · 플립은 10일 안에 만기가 오는 옵션 기준이며 그 아래에서는 변동이 커지기 쉽다고 봅니다', cards,
            { yFmt: (v) => (v < 0 ? '−$' : '$') + big(Math.abs(v)) });
    }
    function opGreeks(main, d) {
        const e = opExpiry(), strikes = e.strikes.filter(opInRange), col = Number(opSet.greek), digits = col === 8 ? 4 : col === 7 ? 2 : 3, name = GREEKS.find(([i]) => i === col)[1];
        const val = (key) => strikes.map((k) => { const r = e[key].get(k); return opQuoted(r) ? r[col] : null; });
        const near = e.strikes.length ? simNear(e, d.spot) : null, ac = near == null ? null : e.call.get(near), ap = near == null ? null : e.put.get(near);
        const both = (i, n) => `콜 ${ac ? ac[i].toFixed(n) : '–'} · 풋 ${ap ? ap[i].toFixed(n) : '–'}`;
        const cards = `<div class="kv">${GREEKS.map(([i, label]) => kvCell(`등가격(${near == null ? '–' : near}) ${label}`, both(i, i === 8 ? 4 : i === 7 ? 2 : 3), i === col ? 'accent' : '')).join('')}</div>`;
        opStrikePlot(main, d, `<span>${GREEKS.map(([i, label]) => opChip('greek', i, label)).join('')}</span>${opLegendCP}`, strikes,
            [{ name: '콜', color: C_CALL, width: 2.2, dots: strikes.length <= 140, ys: val('call') }, { name: '풋', color: C_PUT, width: 2.2, dots: strikes.length <= 140, ys: val('put') }], [],
            `${expLabel(e)} 만기 · 행사가별 ${name} (계약 1주 기준) · 호가가 있는 계약만`, cards, { yFmt: (v) => v.toFixed(digits) });
    }
