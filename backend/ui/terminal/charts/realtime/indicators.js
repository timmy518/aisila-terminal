    function liveIndicatorControls(chart, maParams, opts) {
        const shown = {};  // 지표 이름 -> 그 지표가 놓인 칸
        const setInds = (list) => {
            Object.keys(shown).forEach((name) => { if (!list.includes(name)) { chart.removeIndicator(shown[name], name); delete shown[name]; } });
            list.forEach((name) => { if (!shown[name]) shown[name] = IND_MAIN.includes(name) ? chart.createIndicator(name === 'MA' ? { name, calcParams: maParams } : name, true, { id: 'candle_pane' }) : chart.createIndicator(name, false, { id: 'pane_' + name, height: name === 'VOL' ? 54 : 72 }); });
        };
        setInds(opts && opts.inds ? opts.inds : chartInds);
        return {setInds, fixed: !!(opts && opts.inds)};
    }
