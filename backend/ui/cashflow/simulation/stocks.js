    function cashStockEntries() {
        const stocks = [];
        document.querySelectorAll('.stock-row').forEach(row => {
            const ticker = row.querySelector('.ticker').value;
            const sharesRaw = row.querySelector('.shares').value.replace(/,/g, '');
            const shares = parseFloat(sharesRaw);
            const applyTax = row.querySelector('.apply-tax').checked;
            if(ticker && shares) stocks.push({ ticker: ticker.toUpperCase(), shares, market: row.querySelector('.market').value, apply_tax: applyTax, apply_health: true });
        });
        return stocks;
    }
