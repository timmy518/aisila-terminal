    function restoreAtlasLayers() {
        // 이전 버전에서 다른 화면을 열면서 잠시 꺼 둔 레이어만 복원한다.
        if (Array.isArray(state.nsHold)) {
            for (const id of state.nsHold) {
                const l = layer(id);
                if (l && allowed(l)) state.on[id] = true;
            }
        }
        delete state.nsHold;
        delete state.epiTab;
        for (const selected of [state.on, ...Object.values(state.sel)]) {
            if (selected) delete selected.outbreaks;
        }
        save();
        conf.layers.forEach((l) => { if (state.on[l.id]) turn(l, true); });
        renderLayers();
    }
