    function tossInputs() {
        const keep = {}; TOSS_KEYS.forEach(([k]) => { const el = $('toss-' + k); if (el && el.value) keep[k] = el.value; });
        const act = document.activeElement; if (act && act.id && act.id.startsWith('toss-')) keep._focus = act.id;
        return keep;
    }
    function tossRestore(keep) {
        TOSS_KEYS.forEach(([k]) => { const el = $('toss-' + k); if (el && keep[k]) el.value = keep[k]; });
        if (keep._focus && $(keep._focus)) $(keep._focus).focus();
    }
    function tossPaint() {
        const box = $('set-toss'); if (!box) return;
        const keep = tossInputs(); box.outerHTML = tossSection(); tossRestore(keep);
    }
