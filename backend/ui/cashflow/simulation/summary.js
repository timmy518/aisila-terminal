    function showCashBalance(data) {
        const totalKrw = data.asset_summary.total_krw || 0;
        const foreignUsd = data.asset_summary.foreign_usd || 0;
        const domesticKrw = data.asset_summary.domestic_krw || 0;
        const foreignKrw = data.asset_summary.foreign_breakdown.reduce((sum, item) => sum + item.value_krw, 0);
        const pctForeign = totalKrw > 0 ? ((foreignKrw / totalKrw) * 100).toFixed(1) : "0.0";
        const pctDomestic = totalKrw > 0 ? ((domesticKrw / totalKrw) * 100).toFixed(1) : "0.0";

        document.getElementById('val-total').innerText = formatKRW(totalKrw) + "원";
        document.getElementById('val-foreign').innerText = formatUSD(foreignUsd) + ` · ${pctForeign}%`;
        document.getElementById('val-domestic').innerText = formatKRW(domesticKrw) + "원" + ` · ${pctDomestic}%`;
        return totalKrw;
    }
