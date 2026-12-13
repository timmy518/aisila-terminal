    function cashOtherEntries() {
        const assets = [];
        document.querySelectorAll('.other-row').forEach(row => {
            const name = row.querySelector('.name').value;
            const val1Raw = row.querySelector('.val1').value.replace(/,/g, '');
            const val1 = parseFloat(val1Raw);
            const applyTax = row.querySelector('.apply-tax').checked;
            const applyHealth = row.querySelector('.apply-health').checked;
            if(name && val1) { assets.push({ asset_type: 'other', name: name, principal: val1, annual_rate: 12.0, payment_frequency: 12, interest_type: 'simple', apply_tax: applyTax, apply_health: applyHealth }); }
        });
        return assets;
    }
