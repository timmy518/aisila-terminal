    const formatKRW = (num) => new Intl.NumberFormat('ko-KR', { maximumFractionDigits: 0 }).format(num);
    const formatUSD = (num) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(num);

    async function runSimulation() {
        const payload = { manual_assets: [], stocks: [] };

        document.querySelectorAll('.stock-row').forEach(row => {
            const ticker = row.querySelector('.ticker').value;
            const sharesRaw = row.querySelector('.shares').value.replace(/,/g, '');
            const shares = parseFloat(sharesRaw);
            const applyTax = row.querySelector('.apply-tax').checked;
            if(ticker && shares) payload.stocks.push({ ticker: ticker.toUpperCase(), shares, market: row.querySelector('.market').value, apply_tax: applyTax, apply_health: true });
        });

        document.querySelectorAll('.bond-row').forEach(row => {
            const subType = row.querySelector('.asset-sub-type').value;
            const name = row.querySelector('.name').value;
            const principalRaw = row.querySelector('.principal').value.replace(/,/g, '');
            const principal = parseFloat(principalRaw);
            const rate = parseFloat(row.querySelector('.rate').value);
            const freqVal = row.querySelector('.freq-or-compound').value;
            const applyTax = row.querySelector('.apply-tax').checked;
            if(name && principal && rate) {
                if(subType === 'bond') { payload.manual_assets.push({ asset_type: 'bond', name: name, principal: principal, annual_rate: rate / 100, payment_frequency: parseInt(freqVal), interest_type: 'simple', apply_tax: applyTax, apply_health: true }); } 
                else { payload.manual_assets.push({ asset_type: 'deposit', name: name, principal: principal, annual_rate: rate / 100, payment_frequency: 12, interest_type: freqVal, apply_tax: applyTax, apply_health: true }); }
            }
        });

        document.querySelectorAll('.other-row').forEach(row => {
            const name = row.querySelector('.name').value;
            const val1Raw = row.querySelector('.val1').value.replace(/,/g, '');
            const val1 = parseFloat(val1Raw);
            const applyTax = row.querySelector('.apply-tax').checked;
            const applyHealth = row.querySelector('.apply-health').checked;
            if(name && val1) { payload.manual_assets.push({ asset_type: 'other', name: name, principal: val1, annual_rate: 12.0, payment_frequency: 12, interest_type: 'simple', apply_tax: applyTax, apply_health: applyHealth }); }
        });

        try {
            const btn = document.querySelector('.btn-submit');
            btn.innerHTML = "계산 중...";
            const apiUrl = '/api/simulate';  // 화면과 API가 같은 서버라 상대 주소면 된다 — NAS 주소를 코드에 두지 않는다 (11-06)
            const response = await fetch(apiUrl, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
            const data = await response.json();
            
            document.getElementById('result-section').style.display = 'grid';
            
            const totalKrw = data.asset_summary.total_krw || 0;
            const foreignUsd = data.asset_summary.foreign_usd || 0;
            const domesticKrw = data.asset_summary.domestic_krw || 0;
            const foreignKrw = data.asset_summary.foreign_breakdown.reduce((sum, item) => sum + item.value_krw, 0);
            const pctForeign = totalKrw > 0 ? ((foreignKrw / totalKrw) * 100).toFixed(1) : "0.0";
            const pctDomestic = totalKrw > 0 ? ((domesticKrw / totalKrw) * 100).toFixed(1) : "0.0";

            document.getElementById('val-total').innerText = formatKRW(totalKrw) + "원";
            document.getElementById('val-foreign').innerText = formatUSD(foreignUsd) + ` · ${pctForeign}%`;
            document.getElementById('val-domestic').innerText = formatKRW(domesticKrw) + "원" + ` · ${pctDomestic}%`;

            const foreignDiv = document.getElementById('breakdown-foreign');
            foreignDiv.innerHTML = '';
            if (data.asset_summary.foreign_breakdown && data.asset_summary.foreign_breakdown.length > 0) {
                foreignDiv.style.display = 'block';
                data.asset_summary.foreign_breakdown.forEach(item => {
                    const itemPct = totalKrw > 0 ? ((item.value_krw / totalKrw) * 100).toFixed(1) : "0.0";
                    const row = document.createElement('div');
                    row.style.display = 'flex'; row.style.justifyContent = 'space-between'; row.style.marginTop = '5px';
                    row.innerHTML = `<span style="color:#888;">${item.name}</span><span style="color:var(--text-accent); font-weight:bold;">${formatUSD(item.value_usd)} · ${itemPct}%</span>`;
                    foreignDiv.appendChild(row);
                });
            } else { foreignDiv.style.display = 'none'; }

            const domesticDiv = document.getElementById('breakdown-domestic');
            domesticDiv.innerHTML = '';
            if (data.asset_summary.domestic_breakdown && data.asset_summary.domestic_breakdown.length > 0) {
                domesticDiv.style.display = 'block';
                data.asset_summary.domestic_breakdown.forEach(item => {
                    const itemPct = totalKrw > 0 ? ((item.value_krw / totalKrw) * 100).toFixed(1) : "0.0";
                    const row = document.createElement('div');
                    row.style.display = 'flex'; row.style.justifyContent = 'space-between'; row.style.marginTop = '5px';
                    row.innerHTML = `<span style="color:#888;">${item.name}</span><span style="color:var(--text-blue); font-weight:bold;">${formatKRW(item.value_krw)}원 · ${itemPct}%</span>`;
                    domesticDiv.appendChild(row);
                });
            } else { domesticDiv.style.display = 'none'; }

            const taxData = data.tax_tracking;
            const finIncome = taxData.financial_income_pre_tax;
            const qualIncome = taxData.health_qual_income; 
            const premIncome = taxData.health_prem_income; 

            document.getElementById('val-fin-income').innerText = formatKRW(finIncome) + "원";
            document.getElementById('val-qual-income').innerText = formatKRW(qualIncome) + "원";
            document.getElementById('val-prem-income').innerText = formatKRW(premIncome) + "원";

            const compTaxEl = document.getElementById('status-comp-tax');
            if(finIncome > 20000000) {
                const excess = finIncome - 20000000;
                compTaxEl.innerHTML = `종합과세 대상<br><span style="font-size:0.85rem; color:#888; font-weight:normal; margin-top:8px; display:inline-block;">2,000만 원 초과분 ${formatKRW(excess)}원은 다른 소득과 합쳐 종합소득세율로 과세</span>`;
            } else {
                compTaxEl.innerHTML = `분리과세(15.4%)로 종결`;
            }
            compTaxEl.className = 'status-panel ' + (finIncome > 20000000 ? 'alert' : 'ok');  // 색만 바꾼다 (기준은 위 판정과 같다)

            const qualTextEl = document.getElementById('status-qual-text');
            if(qualIncome > 20000000) {
                qualTextEl.innerHTML = `피부양자 자격 상실 · 지역가입자 전환 대상`;
            } else {
                qualTextEl.innerHTML = `피부양자 자격 유지`;
            }
            qualTextEl.className = 'meta-info ' + (qualIncome > 20000000 ? 'alert' : 'ok');

            const estPremium = (premIncome * 0.08) / 12;
            const healthInsEl = document.getElementById('status-health-ins');
            healthInsEl.innerHTML = `<div style="display:flex; justify-content:space-between; align-items:center;"><span>추정 월 보험료</span> <span>${formatKRW(estPremium)}원</span></div>`;

            renderChart(data.detailed_monthly); 
            renderTaxInfo(data.detailed_monthly); 
            renderTable(data.monthly_cashflow, data.total_annual_cashflow);
            btn.innerHTML = "시뮬레이션 실행";
        } catch (error) {
            alert('시뮬레이션 결과를 받지 못했습니다. 잠시 뒤 다시 실행해 주세요.');
            document.querySelector('.btn-submit').innerHTML = "시뮬레이션 실행";
        }
    }

