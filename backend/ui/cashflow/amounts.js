    function formatNumberOnInput(el) {
        let val = el.value.replace(/[^0-9.]/g, '');
        if (!val) { el.value = ''; return; }
        let parts = val.split('.');
        parts[0] = Number(parts[0]).toLocaleString('ko-KR');
        if (parts.length > 1) { parts[1] = parts.slice(1).join(''); el.value = parts[0] + '.' + parts[1]; } 
        else { el.value = parts[0]; }
    }

    function updateFormulaText(selectElem) {
        const row = selectElem.parentElement;
        let infoSpan = row.querySelector('.formula-info');
        if (!infoSpan) { infoSpan = document.createElement('span'); infoSpan.className = 'formula-info'; row.appendChild(infoSpan); }
        const subType = row.querySelector('.asset-sub-type').value;
        if (subType === 'deposit') {
            if (selectElem.value === 'simple') { infoSpan.innerText = "단리 · 세전 이자 = 원금 × 연이율 · 만기에 한 번에 받는 것으로 계산"; } 
            else { infoSpan.innerText = "월복리 · 매월 이자를 원금에 더해 12개월 굴림 · 만기에 한 번에 받는 것으로 계산"; }
        } else { infoSpan.innerText = ""; }
    }

