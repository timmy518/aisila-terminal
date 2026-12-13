    function opFlow(main, d) {
        const rows = [];
        d.expiries.forEach((e) => [['콜', e.calls], ['풋', e.puts]].forEach(([kind, list]) => list.forEach((r) => { if (r[4] >= 100 && r[4] > r[5]) rows.push([e, kind, r, r[4] * optMid(r) * 100]); })));
        rows.sort((a, b) => b[3] - a[3]);
        main.innerHTML = `<div class="op-table"><table><thead><tr><th>만기</th><th>행사가</th><th>종류</th><th>거래량</th><th>미결제</th><th>거래량/미결제</th><th>가격</th><th>프리미엄</th><th>IV</th><th>현재가 대비</th></tr></thead><tbody>`
            + rows.slice(0, 80).map(([e, kind, r, prem]) => `<tr><td>${expLabel(e)}</td><td>${r[0]}</td><td class="${kind === '콜' ? 'up' : 'down'}">${kind}</td><td>${r[4].toLocaleString('en-US')}</td><td>${r[5].toLocaleString('en-US')}</td>`
                + `<td>${r[5] ? (r[4] / r[5]).toFixed(1) + '배' : '신규'}</td><td>${usd(optMid(r))}</td><td>$${big(prem)}</td><td>${r[6] ? (r[6] * 100).toFixed(1) + '%' : '–'}</td><td>${pctText((r[0] / d.spot - 1) * 100, 1)}</td></tr>`).join('')
            + `</tbody></table></div><div class="op-note">${optVolWord(d)}이 미결제약정보다 많은 계약(100계약 이상) ${rows.length}건 · 프리미엄 큰 순 · 새로 열린 포지션일 가능성이 큰 거래입니다${(d.partial || []).includes('거래량') ? ' · 지금 출처(OCC)에는 거래량이 없어 비어 있습니다' : ''}</div>`;
    }
    function opChain(main, d) {
        const e = opExpiry(), cell = (r, itm) => { const c = itm ? ' class="itm"' : ''; return r ? `<td${c}>${r[6] ? (r[6] * 100).toFixed(1) : '–'}</td><td${c}>${r[7].toFixed(2)}</td><td${c}>${r[5].toLocaleString('en-US')}</td><td${c}>${r[4].toLocaleString('en-US')}</td><td${c}>${r[1].toFixed(2)}</td><td${c}>${r[2].toFixed(2)}</td><td${c}>${r[3].toFixed(2)}</td>` : '<td></td>'.repeat(7); };
        const flip = (html) => html.split('</td>').filter(Boolean).reverse().map((x) => x + '</td>').join('');
        const shown = e.strikes.filter(opInRange), atm = shown.length ? shown.reduce((a, b) => Math.abs(b - d.spot) < Math.abs(a - d.spot) ? b : a) : null;
        const lo = Math.min(...d.expiries.map((x) => x.strikes[0])), hi = Math.max(...d.expiries.map((x) => x.strikes[x.strikes.length - 1])), wider = lo < e.strikes[0] || hi > e.strikes[e.strikes.length - 1];
        main.innerHTML = `<div class="op-table"><table><thead><tr><th class="c" colspan="7">콜</th><th class="c">행사가</th><th class="c" colspan="7">풋</th></tr>`
            + `<tr><th>IV</th><th>델타</th><th>미결제</th><th>거래량</th><th>매수</th><th>매도</th><th>최근가</th><th class="c">${monthDay(e.date)}</th><th>최근가</th><th>매도</th><th>매수</th><th>거래량</th><th>미결제</th><th>델타</th><th>IV</th></tr></thead><tbody>`
            + shown.map((k) => `<tr${k === atm ? ' class="atm"' : ''}>${cell(e.call.get(k), k < d.spot)}<td class="k">${k}</td>${flip(cell(e.put.get(k), k > d.spot))}</tr>`).join('')
            + `</tbody></table></div><div class="op-note">${expLabel(e)} 만기에 상장된 행사가 ${e.strikes.length}개(${e.strikes[0]}~${e.strikes[e.strikes.length - 1]}) 중 ${shown.length}개 표시`
            + `${wider ? ` · 행사가 범위는 만기마다 다릅니다 (전체 만기 ${lo}~${hi})` : ''} · 강조한 줄이 현재가(${usd(d.spot)})에 가장 가까운 행사가 · 색칠한 칸은 내가격(ITM) · IV는 %</div>`;
        // 표가 가장 낮은 행사가부터 시작하므로, 현재가 근처가 바로 보이게 그 줄을 가운데로 옮긴다. 머리줄 두 줄은 겹치지 않게 차례로 붙인다
        const box = main.querySelector('.op-table'), head = box.querySelectorAll('thead tr'), row = box.querySelector('tr.atm');
        if (head.length > 1) [...head[1].cells].forEach((th) => { th.style.top = head[0].offsetHeight + 'px'; });
        if (row) box.scrollTop = Math.max(0, row.offsetTop - box.clientHeight / 2);
    }
