    function renderTable(monthlyData, totalAnnual) {
        const tbody = document.getElementById('table-body');
        tbody.innerHTML = '';
        
        for (let m = 1; m <= 12; m++) {
            const tr = document.createElement('tr');
            const val = monthlyData[m] || 0;
            tr.innerHTML = `<td style="text-align:center;">${m}월</td><td class="val-flow">${formatKRW(val)}</td>`;
            tbody.appendChild(tr);
        }
        
        const trSpecial = document.createElement('tr');
        trSpecial.style.borderTop = "1px dashed var(--border-highlight)";
        trSpecial.style.background = "#0f0d05";
        const specialVal = monthlyData[14] || 0;
        trSpecial.innerHTML = `<td style="text-align:center; color:var(--text-accent); font-weight:bold;">연 1회 소득</td><td class="val-flow" style="color:var(--text-accent);">${formatKRW(specialVal)}</td>`;
        tbody.appendChild(trSpecial);
        
        document.getElementById('total-annual-text').innerText = formatKRW(totalAnnual) + '원';
    }
