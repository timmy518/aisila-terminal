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

    function addRow(containerId, type) {
        const container = document.getElementById(containerId);
        const div = document.createElement('div');
        div.className = `input-row ${type}-row`;
        if(type === 'stock') {
            div.innerHTML = `<select class="market"><option value="US">미국 시장</option><option value="KR">한국 시장</option></select><input type="text" class="ticker" placeholder="티커 (예: SCHD, 005930)"><input type="text" class="shares" placeholder="보유 수량" oninput="formatNumberOnInput(this)"><div class="tax-container"><label><input type="checkbox" class="apply-tax" checked>세금 반영</label></div><button class="btn btn-remove" onclick="this.parentElement.remove()">삭제</button>`;
        } else if(type === 'bond') {
            // 🚀 [디버깅 핵심] 동적으로 추가되는 정기예금 자산이 처음부터 '단리' 수식 문구를 출력하여 칸 크기가 다른 행들과 100% 일치하도록 보정
            div.innerHTML = `<select class="asset-sub-type" onchange="toggleBondInput(this)"><option value="bond">채권</option><option value="deposit" selected>정기예금</option></select><input type="text" class="name" placeholder="예금명"><input type="text" class="principal" placeholder="예치 원금 (원)" oninput="formatNumberOnInput(this)"><input type="number" class="rate" placeholder="연이율 (%)" step="0.1"><select class="freq-or-compound" onchange="updateFormulaText(this)"><option value="simple" selected>단리</option><option value="compound">월복리</option></select><div class="tax-container"><label><input type="checkbox" class="apply-tax" checked>세금 반영</label></div><button class="btn btn-remove" onclick="this.parentElement.remove()">삭제</button><span class="formula-info">단리 · 세전 이자 = 원금 × 연이율 · 만기에 한 번에 받는 것으로 계산</span>`;
        } else if(type === 'other') {
            div.innerHTML = `<input type="text" class="name" placeholder="자산명"><input type="text" class="val1" placeholder="월 수입 (원)" oninput="formatNumberOnInput(this)"><div class="tax-container"><label><input type="checkbox" class="apply-tax">세금</label><label><input type="checkbox" class="apply-health" checked>건보료</label></div><button class="btn btn-remove" onclick="this.parentElement.remove()">삭제</button>`;
        }
        container.appendChild(div);
    }

