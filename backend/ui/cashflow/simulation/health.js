    function showCashHealth(qualIncome, premIncome) {
        document.getElementById('val-qual-income').innerText = formatKRW(qualIncome) + "원";
        document.getElementById('val-prem-income').innerText = formatKRW(premIncome) + "원";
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
    }
