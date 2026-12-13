    function sparkline(values, cls) {
        if (values.length < 2) return '<svg></svg>';
        const lo = Math.min(...values), hi = Math.max(...values), span = hi - lo || 1;
        const points = values.map((v, i) => `${(i / (values.length - 1) * 70).toFixed(1)},${(17 - (v - lo) / span * 16).toFixed(1)}`).join(' ');
        return `<svg viewBox="0 0 70 18" preserveAspectRatio="none" class="${cls}"><polyline fill="none" stroke="currentColor" stroke-width="1.2" vector-effect="non-scaling-stroke" points="${points}"/></svg>`;
    }

    function renderTicker(rows) {
        const track = $('ticker');
        if (tickerNodes.size !== rows.length) {  // 종목 구성이 바뀔 때만 다시 그려서 흐름이 끊기지 않게 한다
            tickerNodes.clear();
            const html = rows.map((r) => `<span class="tk" data-sym="${esc(r.sym)}"><b>${esc(r.name)}</b><i></i><span></span></span>`).join('');
            track.innerHTML = html + html;
            track.querySelectorAll('.tk').forEach((el) => {
                if (!tickerNodes.has(el.dataset.sym)) tickerNodes.set(el.dataset.sym, []);
                tickerNodes.get(el.dataset.sym).push(el);
            });
        }
        rows.forEach((r) => {
            const chg = fmtChange(r);
            (tickerNodes.get(r.sym) || []).forEach((el) => {
                el.children[1].textContent = fmtPrice(r);
                el.children[2].textContent = chg.text;
                el.children[2].className = chg.cls;
            });
        });
    }

    function renderMarkets(groups) {
        $('markets').innerHTML = groups.filter((g) => g.rows.length).map((g) => `<div class="mk-group">${esc(g.title)}</div>` + g.rows.map((r) => {
            const chg = fmtChange(r);
            const trend = marketTf === '5m' || r.spark.length < 2 ? chg.cls : r.spark[r.spark.length - 1] >= r.spark[0] ? 'up' : 'down';
            return `<div class="mk-row" data-sym="${esc(r.sym)}" title="${esc(r.sym)}"><span class="nm">${esc(r.name)}</span>${sparkline(r.spark, trend)}<span class="px">${fmtPrice(r)}</span><span class="pc ${chg.cls}">${chg.text}</span></div>`;
        }).join('')).join('') || '<div class="empty">시세를 불러오지 못했습니다</div>';
        marketNodes.clear();
        $('markets').querySelectorAll('.mk-row').forEach((el) => marketNodes.set(el.dataset.sym, el));
    }

