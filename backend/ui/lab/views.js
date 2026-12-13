    function viewBuild() {
        const v = ws.view, pick = (name) => byVar(name), empty = (text) => ({ spec: { xMode: 'number', panes: [] }, html: `<div class="cap">${esc(text)}</div>` });
        if (v.kind === 'scatter') return labScatter(v, pick, empty);
        if (v.kind === 'hist') return labHistogram(v, pick, empty);
        if (v.kind === 'curve') return labCurve(v, empty);
        if (v.kind === 'corr') return labCorrelation(v);
        return empty('');
    }
