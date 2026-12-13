
    // 행사가를 x축으로 하는 그림들이 같이 쓰는 틀
    // 처음에는 고른 범위 전체가 한 화면에 들어오고, 마우스 휠로 확대해서 행사가 하나하나를 볼 수 있다 (확대 상태는 보기마다 따로 기억)
    function opStrikePlot(main, d, head, strikes, series, marks, note, extra, opts) {
        main.innerHTML = `${extra || ''}<div class="legend">${head}</div><div class="plot op-plot" id="op-p1"></div><div class="op-note">${note} · 행사가 ${strikes.length}개${strikes.length ? `(${strikes[0]}~${strikes[strikes.length - 1]})` : ''}`
            + ` · 마우스 휠로 확대·축소, 끌어서 좌우 이동, 두 번 누르면 전체 보기</div>`;
        plot($('op-p1'), { xs: strikes, series, marks: [{ x: d.spot, label: `현재가 ${usd(d.spot)}`, color: '#ffffff' }].concat(marks || []), xFmt: (v) => String(v), tipX: (v) => `행사가 ${v}`, yFmt: big, zero: true,
            zoom: 'op-' + opView, ...(opts || {}) });
    }
    const opScopeChips = () => `<span>${opChip('scope', 'one', '선택 만기')}${opChip('scope', 'all', '전체 만기')}</span>`;
    const opLegendCP = `<span><i style="background:${C_CALL}"></i>콜</span><span><i style="background:${C_PUT}"></i>풋</span>`;

    function opStrike(main, d) {
        const exps = opSet.scope === 'all' ? d.expiries : [opExpiry()], col = opSet.metric === 'oi' ? 5 : 4;
        const strikes = [...new Set(exps.flatMap((e) => e.strikes))].filter(opInRange).sort((a, b) => a - b);
        const total = (key) => strikes.map((k) => exps.reduce((t, e) => t + ((e[key].get(k) || [])[col] || 0), 0));
        opStrikePlot(main, d, `<span>${opChip('metric', 'oi', '미결제약정')}${opChip('metric', 'vol', '거래량')}</span>${opScopeChips()}${opLegendCP}`, strikes,
            [{ type: 'bar', name: '콜', color: C_CALL, ys: total('call') }, { type: 'bar', name: '풋', color: C_PUT, ys: total('put') }], [],
            `${opSet.scope === 'all' ? '전체 만기 합계' : expLabel(opExpiry()) + ' 만기'} · 행사가별 ${opSet.metric === 'oi' ? '미결제약정' : optVolWord(d)} (계약 수)`);
    }
