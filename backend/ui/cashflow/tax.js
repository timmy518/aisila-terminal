    function renderTaxInfo(detailedData) {
        const container = document.getElementById('tax-info-container');
        container.innerHTML = '';
        detailedData.forEach((asset, index) => {
            const color = palette[index % palette.length];
            const div = document.createElement('div');
            const swatch = document.createElement('span');
            Object.assign(swatch.style, {
                display: 'inline-block', width: '12px', height: '12px',
                backgroundColor: color, marginRight: '8px', borderRadius: '2px',
                verticalAlign: 'middle',
            });
            const name = document.createElement('strong');
            name.style.color = '#ddd';
            name.style.marginRight = '10px';
            name.textContent = asset.name;
            const detail = document.createElement('span');
            detail.style.color = 'var(--text-blue)';
            detail.textContent = asset.tax_info;
            div.append(swatch, name, ' ', detail);
            container.appendChild(div);
        });
    }

    document.querySelectorAll('.freq-or-compound').forEach(el => updateFormulaText(el));

