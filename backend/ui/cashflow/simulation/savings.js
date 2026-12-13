    function cashSavingsEntries() {
        const assets = [];
        document.querySelectorAll('.bond-row').forEach(row => {
            const subType = row.querySelector('.asset-sub-type').value;
            const name = row.querySelector('.name').value;
            const principalRaw = row.querySelector('.principal').value.replace(/,/g, '');
            const principal = parseFloat(principalRaw);
            const rate = parseFloat(row.querySelector('.rate').value);
            const freqVal = row.querySelector('.freq-or-compound').value;
            const applyTax = row.querySelector('.apply-tax').checked;
            if(name && principal && rate) {
                if(subType === 'bond') { assets.push({ asset_type: 'bond', name: name, principal: principal, annual_rate: rate / 100, payment_frequency: parseInt(freqVal), interest_type: 'simple', apply_tax: applyTax, apply_health: true }); } 
                else { assets.push({ asset_type: 'deposit', name: name, principal: principal, annual_rate: rate / 100, payment_frequency: 12, interest_type: freqVal, apply_tax: applyTax, apply_health: true }); }
            }
        });
        return assets;
    }
