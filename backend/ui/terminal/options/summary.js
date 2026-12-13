
    function opExpiryTable(main, d) {
        const rows = d.expiries.map((e, i) => {
            const cV = optSum(e.calls, (r) => r[4]), pV = optSum(e.puts, (r) => r[4]), cO = optSum(e.calls, (r) => r[5]), pO = optSum(e.puts, (r) => r[5]), atm = optAtm(e, d.spot), pain = optMaxPain(e).strike;
            return `<tr class="pick${i === opExp ? ' sel' : ''}" data-exp="${i}"><td>${e.date}</td><td>${e.dte < 1 ? '오늘' : Math.round(e.dte) + '일'}</td><td>${big(cV + pV)}</td><td>${cV ? (pV / cV).toFixed(2) : '–'}</td><td>${big(cO + pO)}</td><td>${cO ? (pO / cO).toFixed(2) : '–'}</td>`
                + `<td>${atm && atm.iv ? (atm.iv * 100).toFixed(1) + '%' : '–'}</td><td>${atm ? `±${usd(atm.move)} (±${atm.pct.toFixed(1)}%)` : '–'}</td><td>${usd(pain)} <span class="${tone(pain - d.spot)}">${pctText((pain / d.spot - 1) * 100, 1)}</span></td></tr>`;
        }).join('');
        main.innerHTML = `<div class="op-table"><table><thead><tr><th>만기</th><th>잔존일</th><th>거래량</th><th>풋/콜 (거래량)</th><th>미결제</th><th>풋/콜 (미결제)</th><th>IV (등가격)</th><th>기대 변동폭</th><th>맥스 페인 (현재가 대비)</th></tr></thead><tbody>${rows}</tbody></table></div>`
            + `<div class="op-note">줄을 누르면 그 만기가 선택됩니다 · 기대 변동폭은 등가격 콜+풋 가격</div>`;
    }
