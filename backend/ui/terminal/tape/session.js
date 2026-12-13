    const kstFormat = new Intl.DateTimeFormat('en-US', { timeZone: 'Asia/Seoul', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', weekday: 'short' });
    const kstNow = () => Object.fromEntries(kstFormat.formatToParts(new Date()).map((x) => [x.type, x.value]));
    const krToday = () => { const k = kstNow(); return `${k.year}-${k.month}-${k.day}`; };
    const krOpenToday = () => (krOpen.day === krToday() ? krOpen.open : null);  // 날짜가 바뀌면 다시 물을 때까지 모름

    // 국내 테이프를 띄울 때 (10-28 사용자 "평일 오전9시~ 미국프리장까지는 국내주식"): 서울 평일 09시부터 뉴욕 04시(프리장 시작 — 여름 서울 17시, 겨울 18시)까지
    function krWindow() {
        const k = kstNow(), e = Object.fromEntries(etFormat.formatToParts(new Date()).map((x) => [x.type, x.value]));
        if (k.weekday === 'Sat' || k.weekday === 'Sun' || Number(k.hour) < 9) return false;
        return `${e.year}-${e.month}-${e.day}` < `${k.year}-${k.month}-${k.day}` || Number(e.hour) < 4;  // 뉴욕이 아직 전날이거나, 같은 날 04시 전
    }
    function krSession() {  // 국내 테이프 머리에 쓰는 장 구분 (KRX 정규장 09:00~15:30, 대체거래소 NXT 프리 08:00~08:50·애프터 15:30~20:00)
        const k = kstNow(), m = Number(k.hour) * 60 + Number(k.minute);
        if (k.weekday === 'Sat' || k.weekday === 'Sun' || krOpenToday() === false) return '휴장';
        return m >= 540 && m < 930 ? '정규장' : m >= 930 && m < 1200 ? 'NXT 애프터' : m >= 480 && m < 530 ? 'NXT 프리' : '장 닫힘';
    }
    // 자동(10-28 사용자): 평일 09시 ~ 미국 프리장 → 국내 · 미국 프리장 ~ 애프터 끝 → 미국 · 나머지 → 크립토.
    // 국내 휴장일(오늘 체결 없음)은 '나머지'로 본다. 겨울(뉴욕 표준시)엔 미국 애프터가 서울 10시에 끝나 09~10시가 겹치는데, 그때는 국내 정규장을 먼저 띄운다
    const tapeKind = () => {
        if (tapeMode !== 'auto') return tapeMode;
        if (krWindow() && krOpenToday() === true) return 'kr';
        const us = marketStatus()[0];
        return us === '프리마켓' || us === '정규장' || us === '애프터마켓' ? 'stock' : 'crypto';
    };
