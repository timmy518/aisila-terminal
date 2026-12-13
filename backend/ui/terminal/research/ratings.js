    function trList(rows, price) {
        const seen = new Set();
        return rows.map((r) => ({ name: trPick(r, 'analystName', 'name', 'expertName', 'analyst'), firm: trPick(r, 'firmName', 'firm', 'company'), rating: trPick(r, 'rating', 'recommendation', 'position', 'ratingText'),
            action: String(trPick(r, 'action', 'ratingAction', 'actionText') || '').toLowerCase(), pt: Number(trPick(r, 'priceTarget', 'convertedPriceTarget', 'target')) || null,
            date: String(trPick(r, 'recommendationDate', 'date', 'ratingDate') || ''), stars: trPick(r, 'numOfStars', 'stars') }))
            .filter((r) => { const key = `${r.name}|${r.firm}`; return !seen.has(key) && seen.add(key); })  // 애널리스트마다 가장 최근 의견 하나 (최신순으로 온다)
            .slice(0, 40).map((r) => {
                const [grade, cls] = gradeOf(r.rating), up = r.pt && price ? (r.pt / price - 1) * 100 : null;
                const m = r.date.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})/), day = m ? `${m[3]}.${pad(+m[1])}.${pad(+m[2])}` : r.date.slice(0, 10).replace(/-/g, '.');
                return `<div class="rs-row rs-rating"><div><span class="firm">${esc(r.firm || r.name || '')}</span>${r.firm && r.name ? ` <small>${esc(r.name)}${r.stars != null ? ` ★${Number(r.stars).toFixed(1)}` : ''}</small>` : ''}<br>`
                    + `<span class="tag ${cls}">${grade}</span> <small>${TR_ACTION[r.action] || esc(r.action)}${day ? ' · ' + day : ''}</small></div><div class="r">${r.pt ? rsMoney(r.pt, 0) : '–'}<br><small class="${tone(up)}">${up == null ? '' : pctText(up)}</small></div></div>`;
            }).join('');
    }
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

