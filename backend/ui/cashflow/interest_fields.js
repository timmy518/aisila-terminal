    function toggleBondInput(select) {
        const row = select.parentElement;
        const nameInput = row.querySelector('.name');
        const principalInput = row.querySelector('.principal');
        const rateInput = row.querySelector('.rate');
        const freqSelect = row.querySelector('.freq-or-compound');

        if(select.value === 'bond') {
            nameInput.placeholder = "채권명"; principalInput.placeholder = "매수 원금 (원)"; rateInput.placeholder = "표면 이율 (%)";
            freqSelect.innerHTML = `<option value="12">매월 지급</option><option value="4">분기 지급</option><option value="2" selected>반기 지급</option><option value="1">연 1회 지급</option>`;
        } else {
            nameInput.placeholder = "예금명"; principalInput.placeholder = "예치 원금 (원)"; rateInput.placeholder = "연이율 (%)";
            freqSelect.innerHTML = `<option value="simple" selected>단리</option><option value="compound">월복리</option>`;
        }
        updateFormulaText(freqSelect);
    }
