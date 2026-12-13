    function opFlow(main, d) {
        const rows = [];
        d.expiries.forEach((e) => [['콜', e.calls], ['풋', e.puts]].forEach(([kind, list]) => list.forEach((r) => { if (r[4] >= 100 && r[4] > r[5]) rows.push([e, kind, r, r[4] * optMid(r) * 100]); })));
        rows.sort((a, b) => b[3] - a[3]);
        main.innerHTML = `<div class="op-table"><table><thead><tr><th>만기</th><th>행사가</th><th>종류</th><th>거래량</th><th>미결제</th><th>거래량/미결제</th><th>가격</th><th>프리미엄</th><th>IV</th><th>현재가 대비</th></tr></thead><tbody>`
            + rows.slice(0, 80).map(([e, kind, r, prem]) => `<tr><td>${expLabel(e)}</td><td>${r[0]}</td><td class="${kind === '콜' ? 'up' : 'down'}">${kind}</td><td>${r[4].toLocaleString('en-US')}</td><td>${r[5].toLocaleString('en-US')}</td>`
                + `<td>${r[5] ? (r[4] / r[5]).toFixed(1) + '배' : '신규'}</td><td>${usd(optMid(r))}</td><td>$${big(prem)}</td><td>${r[6] ? (r[6] * 100).toFixed(1) + '%' : '–'}</td><td>${pctText((r[0] / d.spot - 1) * 100, 1)}</td></tr>`).join('')
            + `</tbody></table></div><div class="op-note">${optVolWord(d)}이 미결제약정보다 많은 계약(100계약 이상) ${rows.length}건 · 프리미엄 큰 순 · 새로 열린 포지션일 가능성이 큰 거래입니다${(d.partial || []).includes('거래량') ? ' · 지금 출처(OCC)에는 거래량이 없어 비어 있습니다' : ''}</div>`;
    }
