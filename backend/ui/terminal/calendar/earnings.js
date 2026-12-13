
    // ---------------------------------------------------------------- 지도 페이지: 실적 일정

    // 종목 이름을 한국어로 볼지 영어로 볼지. 한국어 이름이 없는 종목은 영어 이름이 나온다
    let nameLang = store.get('nameLang', 'ko'), earningRows = null;
    const stockName = (e) => (nameLang === 'ko' && e.ko) || e.name;

    function renderEarnings() {
        if (!earningRows) return;
        const today = new Date().toISOString().slice(0, 10), dayNames = '일월화수목금토';
        let lastDay = '', html = '';
        earningRows.forEach((r) => {
            if (r.date !== lastDay) {
                lastDay = r.date;
                const d = new Date(r.date + 'T00:00:00');
                html += `<div class="cal-day${r.date === today ? ' today' : ''}">${d.getMonth() + 1}/${d.getDate()} (${dayNames[d.getDay()]})</div>`;
            }
            html += `<div class="er-row" title="${esc(r.name)}"><span class="when">${esc(r.time)}</span><span class="sym">${esc(r.sym)}</span><span class="nm">${esc(stockName(r))}</span><span class="eps">${r.eps ? '예상 ' + esc(r.eps) : ''}</span></div>`;
        });
        $('earnings').innerHTML = html || '<div class="empty">4주 안에 예정된 대형주 실적 발표가 없습니다</div>';
    }

    async function loadEarnings() {
        let rows, loading;
        try { ({ rows, loading } = await getJSON('/api/mkt/earnings')); }
        catch (err) { $('earnings').innerHTML = '<div class="empty">실적 일정을 불러오지 못했습니다</div>'; throw err; }
        if (loading) setTimeout(() => loadEarnings().catch(console.warn), 8000);  // 서버가 아직 채우는 중이면 조금 뒤에 다시 받는다
        if (loading && !rows.length) return;
        earningRows = rows;
        renderEarnings();
    }

    function setNameLang(lang) {
        nameLang = lang;
        store.set('nameLang', lang);
        $('btn-names').textContent = lang === 'ko' ? '종목명 한' : '종목명 EN';
        renderEarnings();
        renderCalendar();
    }
