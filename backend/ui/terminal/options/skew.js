    const opQuoted = (r) => r && (r[1] > 0 || r[2] > 0);  // 호가가 있는 계약. 호가 없는 깊은 내가격·외가격은 IV와 그릭스가 튀어서 선 그림에서는 뺀다
    const opNearDelta = (e, key, target) => { let best = null; e[key === 'call' ? 'calls' : 'puts'].forEach((r) => { if (opQuoted(r) && r[6] > 0 && (!best || Math.abs(r[7] - target) < Math.abs(best[7] - target))) best = r; }); return best; };
    function opSkew(main, d) {
        const e = opExpiry(), strikes = e.strikes.filter(opInRange), iv = (key) => strikes.map((k) => { const r = e[key].get(k); return opQuoted(r) && r[6] > 0 ? r[6] * 100 : null; });
        const calls = iv('call'), puts = iv('put'), otm = strikes.map((k, i) => k < d.spot ? puts[i] : calls[i]);  // 현재가 아래는 풋, 위는 콜: 거래가 몰리는 외가격 쪽 IV만 이은 선
        const atm = optAtm(e, d.spot), p25 = opNearDelta(e, 'put', -0.25), c25 = opNearDelta(e, 'call', 0.25), pct = (r) => r ? (r[6] * 100).toFixed(1) + '%' : '–';
        const cards = `<div class="kv">${kvCell('등가격 IV', atm && atm.iv ? (atm.iv * 100).toFixed(1) + '%' : '–')}${kvCell('25델타 풋 IV', pct(p25), '', p25 ? `<em class="flat">행사가 ${p25[0]}</em>` : '')}`
            + `${kvCell('25델타 콜 IV', pct(c25), '', c25 ? `<em class="flat">행사가 ${c25[0]}</em>` : '')}${kvCell('스큐 (풋 − 콜)', p25 && c25 ? pctText((p25[6] - c25[6]) * 100, 1).replace('%', '%p') : '–', p25 && c25 ? tone(c25[6] - p25[6]) : '')}</div>`;
        opStrikePlot(main, d, `<span><i style="background:var(--text-accent)"></i>외가격 기준 IV (현재가 아래는 풋, 위는 콜)</span><span><i style="background:${C_CALL};opacity:.6"></i>콜 IV</span><span><i style="background:${C_PUT};opacity:.6"></i>풋 IV</span>`, strikes,
            [{ name: '콜 IV', color: C_CALL, width: 1, dash: true, ys: calls }, { name: '풋 IV', color: C_PUT, width: 1, dash: true, ys: puts }, { name: '외가격 기준 IV', color: 'var(--text-accent)', width: 2.5, dots: strikes.length <= 140, ys: otm }],
            [], `${expLabel(e)} 만기 · 행사가별 내재변동성(%) · 호가가 있는 계약만 · 스큐가 +면 하락 대비(풋) 수요가 더 큰 상태`, cards, { zero: false, yFmt: (v) => v.toFixed(1) + '%' });
    }
