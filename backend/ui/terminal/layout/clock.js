
    // ---------------------------------------------------------------- 상단 바: 시계, 미국장 상태, 페이지, 테마

    // NYSE 휴장일. 해마다 추가해야 한다 (조기 폐장일은 반영하지 않음)
    const HOLIDAYS = new Set([
        '2026-01-01', '2026-01-19', '2026-02-16', '2026-04-03', '2026-05-25', '2026-06-19', '2026-07-03', '2026-09-07', '2026-11-26', '2026-12-25',
        '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24'
    ]);
    const etFormat = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });

    function marketStatus() {
        const p = Object.fromEntries(etFormat.formatToParts(new Date()).map((x) => [x.type, x.value]));
        // 뉴욕 벽시계 시각을 UTC인 것처럼 다뤄서 날짜 계산을 단순화한다 (서머타임 전환 주말엔 최대 1시간 오차)
        const wall = Date.UTC(p.year, p.month - 1, p.day, p.hour, p.minute, p.second);
        const day0 = Date.UTC(p.year, p.month - 1, p.day);
        const at = (h, m) => day0 + (h * 60 + m) * 60000;
        const isOpenDay = (t) => new Date(t).getUTCDay() % 6 !== 0 && !HOLIDAYS.has(new Date(t).toISOString().slice(0, 10));

        if (isOpenDay(day0)) {
            if (wall < at(4, 0)) return ['휴장', '프리마켓까지', at(4, 0) - wall];
            if (wall < at(9, 30)) return ['프리마켓', '정규장 개장까지', at(9, 30) - wall];
            if (wall < at(16, 0)) return ['정규장', '정규장 마감까지', at(16, 0) - wall];
            if (wall < at(20, 0)) return ['애프터마켓', '애프터마켓 마감까지', at(20, 0) - wall];
        }
        let next = day0 + 86400000;
        while (!isOpenDay(next)) next += 86400000;
        return ['휴장', '다음 프리마켓까지', next + 4 * 3600000 - wall];
    }

    function tick() {
        const now = new Date();
        $('clock').textContent = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${hhmm(now)}:${pad(now.getSeconds())}`;
        const [state, label, ms] = marketStatus();
        const sec = Math.floor(ms / 1000);
        $('mkt-status').innerHTML = `미국 ${state} · ${label}<b>${pad(Math.floor(sec / 3600))}:${pad(Math.floor(sec / 60) % 60)}:${pad(sec % 60)}</b>`;
    }
