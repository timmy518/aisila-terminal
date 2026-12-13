
    // ---- TipRanks 애널리스트별 의견 (공식 API, 서버에 열쇠가 있을 때만). 무료 등급은 한 달 50회라 버튼을 눌렀을 때만 종목당 1회 부른다
    const trPick = (o, ...keys) => { for (const k of keys) if (o[k] != null && o[k] !== '') return o[k]; return null; };  // 항목 이름이 조금 달라도 읽히게 후보를 여럿 둔다
    const TR_ACTION = { initiated: '신규', assigned: '신규', resumed: '재개', upgraded: '상향', downgraded: '하향', reiterated: '유지', maintained: '유지' };
    function trUsage(u) {
        if (!u || typeof u !== 'object') return '';
        const find = (re) => { const k = Object.keys(u).find((key) => re.test(key) && typeof u[key] === 'number'); return k ? u[k] : null; };
        const left = find(/remain/i), limit = find(/limit/i), used = find(/used/i);
        return left != null ? `이번 달 ${left}회 남음` : limit != null && used != null ? `이번 달 ${Math.max(0, limit - used)}회 남음` : '';
    }
    function trBar() {
        if (rs.analyst && rs.analyst.source === 'tipranks') return `<div class="rs-src"><span>Data: TipRanks · 애널리스트별 최근 의견</span><span>최신순</span></div>`;
        if (!rs.tr || !rs.tr.enabled) return '';
        if (rs.trRows) return `<div class="rs-src"><span>Data by TipRanks · 애널리스트별 최근 의견</span><span>${rs.trTs ? ago(rs.trTs) + ' 받음' : ''}</span></div>`;
        const note = rs.trErr ? `<span class="down">${esc(rs.trErr)}</span>` : `<span>${trUsage(rs.tr.usage) || esc(rs.tr.error || '')}</span>`;
        return `<div class="rs-src"><button type="button" class="chip" data-tr="1"${rs.trBusy ? ' disabled' : ''} title="TipRanks 공식 API에서 이 종목의 애널리스트별 의견을 받습니다. 누를 때마다 호출 1회를 씁니다 (받은 뒤 하루 동안은 다시 쓰지 않음)">${rs.trBusy ? '받는 중...' : 'TipRanks 의견 받기'}</button>${note}</div>`;
    }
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

