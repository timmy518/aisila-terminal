
    // ---------------------------------------------------------------- 차트 페이지: 실시간 차트(기본)와 TradingView 위젯

    const CHART_DEFAULTS = ['OANDA:SPX500USD', 'CAPITALCOM:US100', 'NASDAQ:SOXX', 'OANDA:US2000USD', 'CAPITALCOM:VIX', 'OANDA:USB10YUSD'];
    const CHART_LAYOUTS = { '1x1': [1, 1], '2x1': [2, 1], '2x2': [2, 2], '3x2': [3, 2] };
    let chartSymbols = CHART_DEFAULTS, chartInterval = store.get('chartInterval', '15'), chartLayout = store.get('chartLayout', '3x2'), chartEngine = store.get('chartEngine', 'live'), chartsBuilt = false, chartStops = [];
    try { chartSymbols = JSON.parse(store.get('chartSymbols', 'null')) || CHART_DEFAULTS; } catch {}
    if (!CHART_LAYOUTS[chartLayout]) chartLayout = '3x2';

    function tvWidget(cell, symbol, interval, extra) {
        const box = document.createElement('div');
        box.className = 'tradingview-widget-container';
        box.style.cssText = 'height:100%;width:100%';
        box.innerHTML = '<div class="tradingview-widget-container__widget" style="height:100%;width:100%"></div>';
        const script = document.createElement('script');  // 위젯 스크립트는 자기 태그 안의 JSON을 설정으로 읽는다
        script.src = 'https://s3.tradingview.com/external-embedding/embed-widget-advanced-chart.js';
        script.async = true;
        script.text = JSON.stringify(Object.assign({ autosize: true, symbol, interval, timezone: 'Asia/Seoul', theme: 'dark', style: '1', locale: 'kr',
            allow_symbol_change: true, hide_side_toolbar: true, save_image: false, backgroundColor: 'rgba(0, 0, 0, 1)', support_host: 'https://www.tradingview.com' }, extra || {}));
        box.appendChild(script);
        cell.appendChild(box);
    }
