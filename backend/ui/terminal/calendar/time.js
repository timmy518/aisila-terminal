
    // ---------------------------------------------------------------- 주요 경제일정: 월간 달력 + 고른 날의 일정

    let calEvents = [], calMonth = new Date(new Date().getFullYear(), new Date().getMonth(), 1), calPick = '';
    const dayKey = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

    // 미 동부 시각(날짜 + "HH:MM")을 이 컴퓨터 시각으로 바꾼다. 서머타임은 그날 기준으로 반영된다
    function eastern(date, time) {
        const [y, mo, d] = date.split('-').map(Number), [h, mi] = (time || '08:30').split(':').map(Number);
        const wall = Date.UTC(y, mo - 1, d, h, mi), guess = wall + 5 * 3600000;
        const p = Object.fromEntries(etFormat.formatToParts(new Date(guess)).map((x) => [x.type, x.value]));
        return new Date(guess - (Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute) - wall));
    }
