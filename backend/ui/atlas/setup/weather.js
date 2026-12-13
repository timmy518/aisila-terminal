    function bindAtlasWeather() {
        el('at-wx').innerHTML = WINDY.map(([id, name]) => `<option value="${id}">${name}</option>`).join(''); el('at-wx').onchange = (ev) => setWeather(ev.target.value);
        el('at-boats').onclick = () => globeView(true, 'boats:vf'); el('at-ns').onclick = () => globeView(true, NULLSCHOOL.some((n) => n[0] === globeView.path) ? globeView.path : NULLSCHOOL[0][0]); el('at-ns-bar').onclick = (ev) => { const v = ev.target.dataset.ns; if (v === 'close') globeView(false); else if (v) globeView(true, v); };
        map.on('movestart', () => { if (wxKind) el('at-wx-frame').style.opacity = 0; });
    }
