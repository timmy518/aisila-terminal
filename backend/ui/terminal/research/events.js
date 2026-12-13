    $('rs-insider').addEventListener('click', async (ev) => {
        if (!rsKorean(rsSym)) return;
        const more = ev.target.closest('[data-dart-page]');
        if (more) { rsFetchDart(Number(more.dataset.dartPage), true); return; }
        const btn = ev.target.closest('[data-receipt]');
        if (!btn) return;
        const { receipt } = btn.dataset, mine = rsSeq, panel = dartPanel(true);
        const detail = panel.details[receipt] || (panel.details[receipt] = {});
        detail.open = !detail.open;
        if (detail.open && !detail.busy && !detail.rows) {
            detail.busy = true; detail.error = false;
            rsRenderDart($('rs-insider'), true);
            try {
                const data = await getJSON(`/api/mkt/stock/${encodeURIComponent(rsSym)}/insider?receipt=${encodeURIComponent(receipt)}`);
                detail.rows = data.rows;
            } catch { detail.error = true; }
            detail.busy = false;
        }
        if (mine === rsSeq) rsRenderDart($('rs-insider'), true);
    });

    $('rs-feed').addEventListener('click', (ev) => {
        const btn = ev.target.closest('[data-dart-page]');
        if (btn && rsKorean(rsSym)) rsFetchDart(Number(btn.dataset.dartPage));
    });

