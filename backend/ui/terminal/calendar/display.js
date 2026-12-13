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

    function renderCalendar() {
        const today = dayKey(new Date()), year = calMonth.getFullYear(), month = calMonth.getMonth();
        if (!calPick) calPick = today;
        const levels = {}, bigEarn = new Set();  // 날짜 -> 그날 가장 중요한 일정의 등급 / 초대형주 실적이 있는 날
        calEvents.forEach((e) => { if (e.level >= 2) levels[e.day] = Math.max(levels[e.day] || 0, e.level); });
        calEarn.forEach((e) => { if (e.cap >= 100e9) bigEarn.add(e.day); });
        const weeks = Math.ceil((new Date(year, month, 1).getDay() + new Date(year, month + 1, 0).getDate()) / 7);
        let cells = [...'일월화수목금토'].map((w) => `<span>${w}</span>`).join('');
        for (let i = 0; i < weeks * 7; i++) {
            const d = new Date(year, month, 1 - new Date(year, month, 1).getDay() + i), key = dayKey(d);
            const cls = [d.getMonth() !== month && 'out', key === today && 'today', key === calPick && 'sel'].filter(Boolean).join(' ');
            const dots = (levels[key] ? `<i class="dot ${levels[key] === 3 ? 'hi' : 'mid'}"></i>` : '') + (bigEarn.has(key) ? '<i class="dot earn"></i>' : '');
            cells += `<button type="button" data-day="${key}" class="${cls}">${d.getDate()}${dots ? `<span class="dots">${dots}</span>` : ''}</button>`;
        }
        $('cal-month').textContent = `${year}-${pad(month + 1)}`;
        $('cal-grid').innerHTML = cells;

        const picked = new Date(calPick + 'T00:00:00'), onDay = (list) => list.filter((e) => e.day === calPick);
        const econ = onDay(calEvents).filter((e) => calScope === 'all' || e.level >= 2).sort((a, b) => a.at - b.at || b.level - a.level);
        const stock = (e) => `<b>${esc(e.sym)}</b>${esc(stockName(e))}`;
        let html = `<div class="cal-day${calPick === today ? ' today' : ''}">${picked.getMonth() + 1}/${picked.getDate()} (${'일월화수목금토'[picked.getDay()]})${calPick === today ? ' · 오늘' : ''} · 한국시간 · 경제일정 ${econ.length}건</div>`;
        html += econ.map((e) => eventRow(e, false)).join('') || `<div class="empty" style="padding:6px 8px">${calScope === 'all' ? '일정 없음' : '주요 일정 없음'}</div>`;
        html += calSection('earn', '실적 발표', onDay(calEarn).sort((a, b) => b.cap - a.cap), (e) =>
            `<div class="cal-row"><span>${e.time || '–'}</span><i class="dot earn"></i><span class="ttl" title="${esc(e.name)}">${stock(e)}</span><span class="fc">${e.eps ? '예상 ' + esc(e.eps) : ''}</span></div>`);
        html += calSection('div', '배당락', onDay(calDiv), (e) =>
            `<div class="cal-row"><span>배당</span><i class="dot ok"></i><span class="ttl" title="${esc(e.name)}">${stock(e)}</span><span class="fc">${e.rate != null ? '$' + Number(e.rate).toFixed(2) : ''}${e.pay ? ' · 지급 ' + monthDay(e.pay) : ''}</span></div>`);
        html += calSection('split', '액면분할', onDay(calSplits), (e) =>
            `<div class="cal-row"><span>분할</span><i class="dot low"></i><span class="ttl" title="${esc(e.name)}">${stock(e)}</span><span class="fc">${esc(e.ratio)}</span></div>`);
        const upcoming = calEvents.filter((e) => e.level >= 2 && e.at > Date.now() && e.day !== calPick).sort((a, b) => a.at - b.at).slice(0, 6);
        if (upcoming.length) html += `<div class="cal-day">다가오는 주요 일정</div>` + upcoming.map((e) => eventRow(e, true)).join('');
        $('calendar').innerHTML = html;
    }

    // 파이낸셜주스가 배포하는 공식 달력 위젯을 그대로 띄운다 (그쪽에 뜨는 일정을 전부 볼 수 있다)
    function toggleFj(open) {
        $('fj-overlay').hidden = !open;
        const box = $('fj-box');
        if (!open || box.firstChild) return;  // 처음 열 때만 불러온다
        const width = Math.max(320, box.clientWidth - 20), height = Math.max(400, box.clientHeight - 4);
        box.innerHTML = `<iframe title="FinancialJuice 경제 달력" width="${width}" height="${height}" src="https://feed.financialjuice.com/widgets/ecocal.aspx?wtype=ECOCAL&mode=table&container=fj-box&width=${width}px&height=${height}px&backC=000000&fontC=cccccc&affurl="></iframe>`;
    }
