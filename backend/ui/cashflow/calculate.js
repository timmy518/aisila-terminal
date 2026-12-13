    async function runSimulation() {
        const stocks = cashStockEntries();
        const payload = {manual_assets: cashSavingsEntries().concat(cashOtherEntries()), stocks};

        try {
            const btn = document.querySelector('.btn-submit');
            btn.innerHTML = "계산 중...";
            const data = await requestCashSimulation(payload);
            
            document.getElementById('result-section').style.display = 'grid';
            
            const totalKrw = showCashBalance(data);
            showCashBreakdown('breakdown-foreign', data.asset_summary.foreign_breakdown, totalKrw,
                item => formatUSD(item.value_usd), 'var(--text-accent)');
            showCashBreakdown('breakdown-domestic', data.asset_summary.domestic_breakdown, totalKrw,
                item => formatKRW(item.value_krw) + '원', 'var(--text-blue)');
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

