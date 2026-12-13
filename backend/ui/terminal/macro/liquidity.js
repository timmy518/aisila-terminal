
    function renderLiquidity() {
        const q = macro.liquidity;
        if (!q) { $('liquidity').innerHTML = noDataWhy('liquidity'); return; }
        const usd = (v) => Math.abs(v) >= 0.1 ? `${v.toFixed(2)}조` : `${Math.round(v * 10000).toLocaleString('en-US')}억`;  // 단위: 조 달러
        const delta = (v) => `<span class="${v > 0 ? 'up' : v < 0 ? 'down' : 'flat'}">${v > 0 ? '+' : v < 0 ? '−' : ''}${usd(Math.abs(v))}</span>`;
        staleSub('liq-sub', `${monthDay(q.asof)} 기준 · 달러`, 'liquidity');
        $('liquidity').innerHTML = `<div><span class="g-big" style="color:var(--text-bright)">${q.net.toFixed(2)}조</span> <span class="g-note">순유동성</span></div>`
            + `<div class="g-note" style="color:var(--text-main)">4주 ${delta(q.chg4)} · 13주 ${delta(q.chg13)}</div>${sparkline(q.spark, q.chg13 >= 0 ? 'up' : 'down')}`
            + q.parts.map((p) => `<div class="g-row"><span>${esc(p.name)}</span><span>${usd(p.value)}</span><span>${delta(p.chg13)}</span></div>`).join('')
            + `<div class="g-note" title="순유동성 = 연준 총자산 − 재무부 일반계정 − 역레포. 늘면 시중에 돈이 풀리는 방향입니다.">= 총자산 − 재무부 계정 − 역레포 · 오른쪽은 13주 변화</div>`;
    }
