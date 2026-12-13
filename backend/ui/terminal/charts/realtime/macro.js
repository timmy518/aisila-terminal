    function paintEconomicSeries(data, feed, chart, setAll, nameBox, say) {
        const o = data.o || data.v, h = data.h || data.v, l = data.l || data.v;
        chart.setStyles({ candle: { type: 'area' } });
        setAll(data.t.map((day, i) => [day * 86400, o[i], h[i], l[i], data.v[i], 0]));
        nameBox.textContent = `${data.name || feed.sym} ${data.unit || ''}`.trim();
        say(`FRED · ${{ D: '일별', W: '주별', M: '월별', Q: '분기별', A: '연간' }[data.freq] || ''} 자료 (실시간 아님)`, false);
    }
