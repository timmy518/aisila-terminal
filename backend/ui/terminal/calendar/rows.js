    function eventRow(e, withDate) {
        const detail = [e.actual && `실제 ${esc(e.actual)}`, e.forecast && `예상 ${esc(e.forecast)}`, e.previous && `이전 ${esc(e.previous)}`].filter(Boolean).join(' · ');
        const when = withDate ? `${e.at.getMonth() + 1}/${e.at.getDate()}` : e.allDay ? '종일' : hhmm(e.at);
        const country = e.country && e.country !== '미국' ? `<em>${esc(e.country)}</em>` : '';
        return `<div class="cal-row${e.at < Date.now() ? ' past' : ''}"><span>${when}</span><i class="dot ${e.level === 3 ? 'hi' : e.level === 2 ? 'mid' : 'low'}"></i><span class="ttl" title="${esc(e.title)}">${country}${esc(e.title)}</span><span class="fc">${detail}</span></div>`;
    }

    // 실적·배당·분할 묶음. 길면 8줄만 보여주고 나머지는 눌러서 편다
    function calSection(key, title, rows, toRow) {
        if (!rows.length) return '';
        const shown = calOpen[key] ? rows : rows.slice(0, 8);
        return `<div class="cal-day">${title} ${rows.length}건</div>` + shown.map(toRow).join('')
            + (rows.length > 8 ? `<button type="button" class="cal-more" data-more="${key}">${calOpen[key] ? '접기' : `외 ${rows.length - 8}건 더 보기`}</button>` : '');
    }
