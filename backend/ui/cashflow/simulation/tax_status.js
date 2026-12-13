    function showCashIncome(finIncome) {
        document.getElementById('val-fin-income').innerText = formatKRW(finIncome) + "원";
        const compTaxEl = document.getElementById('status-comp-tax');
        if(finIncome > 20000000) {
            const excess = finIncome - 20000000;
            compTaxEl.innerHTML = `종합과세 대상<br><span style="font-size:0.85rem; color:#888; font-weight:normal; margin-top:8px; display:inline-block;">2,000만 원 초과분 ${formatKRW(excess)}원은 다른 소득과 합쳐 종합소득세율로 과세</span>`;
        } else {
            compTaxEl.innerHTML = `분리과세(15.4%)로 종결`;
        }
        compTaxEl.className = 'status-panel ' + (finIncome > 20000000 ? 'alert' : 'ok');  // 색만 바꾼다 (기준은 위 판정과 같다)
    }
