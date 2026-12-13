    function showCashResults(data) {
        document.getElementById('result-section').style.display = 'grid';

        const totalKrw = showCashBalance(data);
        showCashBreakdown('breakdown-foreign', data.asset_summary.foreign_breakdown, totalKrw,
            item => formatUSD(item.value_usd), 'var(--text-accent)');
        showCashBreakdown('breakdown-domestic', data.asset_summary.domestic_breakdown, totalKrw,
            item => formatKRW(item.value_krw) + '원', 'var(--text-blue)');
        const taxData = data.tax_tracking;
        const finIncome = taxData.financial_income_pre_tax;
        const qualIncome = taxData.health_qual_income; 
        const premIncome = taxData.health_prem_income; 

        showCashIncome(finIncome);
        showCashHealth(qualIncome, premIncome);

        renderChart(data.detailed_monthly); 
        renderTaxInfo(data.detailed_monthly); 
        renderTable(data.monthly_cashflow, data.total_annual_cashflow);
    }
