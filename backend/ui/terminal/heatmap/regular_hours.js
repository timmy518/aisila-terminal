    // 체결 시각이 미국 정규장(뉴욕 평일 9:30~16:00)인가 — Finnhub 체결에는 장 구분이 없어서
    const NY_TIME = new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
    function usRegular(ms) {
        const p = Object.fromEntries(NY_TIME.formatToParts(new Date(ms > 1e12 ? ms : Date.now())).map((x) => [x.type, x.value]));
        const m = Number(p.hour) * 60 + Number(p.minute);
        return p.weekday !== 'Sat' && p.weekday !== 'Sun' && m >= 570 && m < 960;
    }
    function paintMapExt() { ['pmap-ext', 'mapbig-ext'].forEach((id) => { if ($(id)) chips(id, [['reg', '정규장'], ['ext', '시간외 포함']], mapExt ? 'ext' : 'reg', setMapExt); }); }
    function setMapExt(v) {  // 고르면 서버 자료로 다시 그린 뒤 고른 방식대로 받은 틱을 다시 얹는다
        mapExt = v === 'ext'; store.set('mapExt', mapExt ? 'ext' : 'reg'); paintMapExt();
        loadMap().catch((err) => console.warn(err));
    }
