    function renderTaxInfo(detailedData) {
        const container = document.getElementById('tax-info-container');
        container.innerHTML = '';
        detailedData.forEach((asset, index) => {
            const color = palette[index % palette.length];
            const div = document.createElement('div');
            div.innerHTML = `<span style="display:inline-block; width:12px; height:12px; background-color:${color}; margin-right:8px; border-radius:2px; vertical-align:middle;"></span><strong style="color:#ddd; margin-right:10px;">${asset.name}</strong> <span style="color:var(--text-blue);">${asset.tax_info}</span>`;
            container.appendChild(div);
        });
    }

    document.querySelectorAll('.freq-or-compound').forEach(el => updateFormulaText(el));

