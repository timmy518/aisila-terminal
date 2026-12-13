    let opSym = store.get('opSym', 'SPY'), opData = null, opErr = '', opView = store.get('opView', 'summary'), opExp = 0, opWide = store.get('opWide', '20');
    const opSet = { metric: 'oi', scope: 'one', greek: 7 };  // 보기 안에서 고르는 값: 미결제/거래량, 선택 만기/전체 만기, 그릭스 종류(줄의 칸 번호)
    const sim = { tpl: 'longcall', legs: [], day: 0 };
    const OP_VIEWS = [['summary', '요약'], ['expiry', '만기별 통계'], ['strike', '미결제 · 거래량'], ['skew', 'IV 스큐'], ['term', '기간 구조'], ['pain', '맥스 페인'],
        ['gex', '감마 노출'], ['greeks', '그릭스'], ['flow', '이상 거래'], ['chain', '체인'], ['sim', '손익 시뮬레이션']];
    const GREEKS = [[7, '델타'], [8, '감마'], [9, '세타'], [10, '베가']];
    const C_CALL = '#22dd66', C_PUT = '#ff4444';
    const expLabel = (e) => `${monthDay(e.date)} (${e.dte < 1 ? '오늘' : Math.round(e.dte) + '일'})`;
    const opChip = (key, value, label) => `<button type="button" class="chip${String(opSet[key]) === String(value) ? ' on' : ''}" data-set="${key}:${value}">${label}</button>`;

