    function applyLiveStyles(chart) {
        const up = getComputedStyle(document.documentElement).getPropertyValue('--text-up').trim() || '#22dd66', down = getComputedStyle(document.documentElement).getPropertyValue('--text-down').trim() || '#ff4444';
        chart.setStyles({ grid: { horizontal: { color: '#141414' }, vertical: { color: '#141414' } },
            candle: { bar: { upColor: up, downColor: down, noChangeColor: '#888888', upBorderColor: up, downBorderColor: down, upWickColor: up, downWickColor: down }, tooltip: { text: { size: 11 } } },
            indicator: { tooltip: { text: { size: 11 } } }, xAxis: { tickText: { size: 10 } }, yAxis: { tickText: { size: 10 } } });
    }
