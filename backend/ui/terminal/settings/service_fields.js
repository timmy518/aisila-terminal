    function optInputs() {
        const keep = {}; OPT_KEY_ROWS.forEach(([k]) => { const el = $('opk-' + k); if (el && el.value) keep[k] = el.value; });
        const act = document.activeElement; if (act && act.id && act.id.startsWith('opk-')) keep._focus = act.id;
        return keep;
    }
    function optRestore(keep) {
        OPT_KEY_ROWS.forEach(([k]) => { const el = $('opk-' + k); if (el && keep[k]) el.value = keep[k]; });
        if (keep._focus && $(keep._focus)) $(keep._focus).focus();
    }
    function optPaint() {
        const box = $('set-optkeys'); if (!box) return;
        const keep = optInputs(); box.outerHTML = optKeysSection(); optRestore(keep);
    }
