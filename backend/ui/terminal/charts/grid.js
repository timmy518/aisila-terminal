
    // 모든 칸을 같은 방식으로 그린다: '실시간'이면 전부 우리 엔진(칸마다 왼쪽 위에서 종목을 바꾼다), 'TradingView'면 전부 위젯(위젯 안에서 종목을 바꾼다)
    function buildCharts() {
        const [cols, rows] = CHART_LAYOUTS[chartLayout], grid = $('charts');
        chartStops.forEach((stop) => stop && stop()); chartStops = [];
        grid.style.gridTemplateColumns = `repeat(${cols}, minmax(0, 1fr))`;
        grid.style.gridTemplateRows = `repeat(${rows}, minmax(0, 1fr))`;
        grid.innerHTML = '';
        for (let i = 0; i < cols * rows; i++) { grid.appendChild(document.createElement('div')); buildCell(i); }  // 위젯이 자기 틀의 크기를 덮어쓰므로 칸을 따로 둔다
        $('ch-sub').textContent = chartEngine === 'live' ? `실시간 ${cols * rows}칸 · 칸마다 왼쪽 위에서 종목을 바꿀 수 있습니다` : `TradingView 위젯 ${cols * rows}칸`;
        chartsBuilt = true;
    }

    function buildCell(i) {
        const cell = $('charts').children[i], symbol = chartSymbols[i] || CHART_DEFAULTS[i % CHART_DEFAULTS.length];
        if (chartStops[i]) chartStops[i]();
        chartStops[i] = null;
        cell.innerHTML = '';
        if (chartEngine !== 'live') return tvWidget(cell, symbol, chartInterval);
        const asWidget = () => { if (chartStops[i]) chartStops[i](); chartStops[i] = null; cell.innerHTML = ''; tvWidget(cell, symbol.replace(/^([A-Za-z_0-9]{2,12})-(?=.)/, (all, ex) => KNOWN_EX.has(ex.toUpperCase()) ? ex + ':' : all), chartInterval); };
        const feed = chartFeed(symbol), perp = feed.kind === 'yahoo' ? PERP_OF[feed.sym] : null, future = feed.kind === 'hl' || feed.kind === 'bnf' ? FUTURE_OF[feed.sym] : null;
        const swap = perp ? { to: perp, label: '무기한(실시간)으로', tip: '이 상품은 무료 출처가 값을 늦게, 10~15초에 한 번쯤만 줍니다. 같은 것을 따라가는 무기한 선물로 바꾸면 체결마다 움직입니다 (24시간 거래, 거래소 상품과 값이 조금 다릅니다)' }
            : future ? { to: future, label: '선물(지연)로', tip: '거래소의 실제 선물로 되돌립니다 (무료 출처는 10분쯤 늦고 드문드문 바뀝니다)' } : null;
        chartStops[i] = liveChart(cell, feed, chartInterval, { symbol, swap, onWidget: asWidget, onSymbol: (next) => {
            if (!next || next === symbol) return;
            chartSymbols = Array.from({ length: Math.max(chartSymbols.length, i + 1) }, (_, k) => k === i ? next : chartSymbols[k] || CHART_DEFAULTS[k % CHART_DEFAULTS.length]);
            store.set('chartSymbols', JSON.stringify(chartSymbols));
            $('ch-symbols').value = chartSymbols.join(', ');
            buildCell(i);
        } });
    }

    function setCharts(symbols) {
        chartSymbols = symbols;
        store.set('chartSymbols', JSON.stringify(symbols));
        $('ch-symbols').value = symbols.join(', ');
        buildCharts();
    }
