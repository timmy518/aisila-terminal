
    // 경제일정 외에 그날의 실적 발표·배당락·액면분할도 같이 보여준다. calScope가 all이면 다른 나라와 덜 중요한 일정까지 나온다
    let calEarn = [], calDiv = [], calSplits = [], calScope = store.get('calScope', 'main'), calOpen = {};

    async function loadCalendar() {
        let data;
        try { data = await getJSON('/api/mkt/calmonth'); }
        catch (err) {  // 월간 일정을 못 받으면 이번 주 일정으로 대신한다
            const { events } = await getJSON('/api/mkt/calendar');
            data = { events: [] };
            calEvents = events.map((e) => ({ at: new Date(e.ts * 1000), title: e.title, level: e.impact === 'High' ? 3 : 2, actual: '', forecast: e.forecast, previous: e.previous }));
        }
        if (data.events.length) calEvents = data.events.map((e) => {
            const timed = /^\d\d:\d\d$/.test(e.time);  // "All Day"처럼 시각이 없는 일정도 있다
            return { ...e, allDay: !timed, at: eastern(e.date, timed ? e.time : '00:00') };
        });
        calEarn = (data.earnings || []).map((e) => ({ ...e, at: eastern(e.date, e.time === '장전' ? '08:00' : e.time === '장후' ? '16:30' : '12:00') }));
        calDiv = (data.dividends || []).map((e) => ({ ...e, at: eastern(e.date, '09:30') }));
        calSplits = (data.splits || []).map((e) => ({ ...e, at: eastern(e.date, '09:30') }));
        [calEvents, calEarn, calDiv, calSplits].forEach((list) => list.forEach((e) => { e.day = dayKey(e.at); }));
        renderCalendar();
        if (data.loading) setTimeout(() => loadCalendar().catch(console.warn), 8000);  // 서버가 아직 채우는 중이면 조금 뒤에 다시 받는다
    }

