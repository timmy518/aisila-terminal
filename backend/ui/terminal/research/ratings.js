    async function trFetch() {
        const mine = rsSeq, sym = rsSym;
        rs.trBusy = true; rs.trErr = ''; rsRenderTarget();
        try {
            const res = await fetch(`/api/mkt/stock/${encodeURIComponent(sym)}/tipranks`, { method: 'POST' }), data = await res.json().catch(() => ({}));
            if (mine !== rsSeq) return;
            if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
            rs.trRows = data.rows; rs.trTs = data.ts;
            getJSON('/api/mkt/tipranks').then((st) => { if (mine === rsSeq) rs.tr = st; }).catch(() => {});
        } catch (err) { if (mine === rsSeq) rs.trErr = String(err.message || err).slice(0, 80); }
        if (mine === rsSeq) { rs.trBusy = false; rsRenderTarget(); }
    }

