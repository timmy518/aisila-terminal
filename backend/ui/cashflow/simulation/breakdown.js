    function showCashBreakdown(id, items, totalKrw, format, color) {
        const container = document.getElementById(id);
        container.innerHTML = '';
        container.style.display = items && items.length ? 'block' : 'none';
        for (const item of items || []) {
            const itemPct = totalKrw > 0 ? ((item.value_krw / totalKrw) * 100).toFixed(1) : "0.0";
            const row = document.createElement('div');
            row.style.display = 'flex';
            row.style.justifyContent = 'space-between';
            row.style.marginTop = '5px';
            const label = document.createElement('span');
            label.style.color = '#888';
            label.textContent = item.name;
            const value = document.createElement('span');
            value.style.color = color;
            value.style.fontWeight = 'bold';
            value.textContent = format(item) + ' · ' + itemPct + '%';
            row.append(label, value);
            container.appendChild(row);
        }
    }
