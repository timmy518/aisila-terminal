    let rsSym = rsNormalize(store.get('rsSym', 'AAPL')), rsLoaded = '', rs = {}, rsSeq = 0, rsFin = store.get('rsFin', 'quarters'), rsFeed = store.get('rsFeed', 'news'), rsChartFor = '', rsNewsSoon = 0;
    let rsRecent = [];
    try { rsRecent = [...new Set(JSON.parse(store.get('rsRecent', '[]')).map(rsNormalize))]; } catch {}
    const RS_STATE = { REGULAR: '정규장', PRE: '프리마켓', POST: '애프터마켓', CLOSED: '장 마감', PREPRE: '장 시작 전', POSTPOST: '장 마감' };
    const RS_RATING = { strong_buy: '적극 매수', buy: '매수', hold: '보유', underperform: '매도', sell: '매도', none: '' };
    const RS_ACTION = { up: '상향', down: '하향', init: '신규', main: '유지', reit: '유지' };
    const RS_SIDE = { buy: ['매수', 'up'], sell: ['매도', 'down'], acquire: ['취득', 'flat'], dispose: ['처분', 'flat'], other: ['기타', 'flat'] };
    const RS_FORMS = { '10-K': '연간 보고서', '10-Q': '분기 보고서', '8-K': '수시 공시', '3': '내부자 최초 보유 신고', '4': '내부자 거래 신고', '5': '내부자 연간 신고', '144': '내부자 매도 예정 신고',
        'DEF 14A': '주주총회 안건', 'DEFA14A': '주주총회 추가 자료', 'S-8': '임직원 주식보상 등록', 'S-1': '증권 신고서', 'S-3': '증권 신고서', '13F-HR': '기관 보유 보고', 'SC 13G': '대량 보유 보고',
        'SC 13G/A': '대량 보유 보고(정정)', 'SC 13D': '대량 보유 보고(경영 참여)', '6-K': '해외기업 수시 공시', '20-F': '해외기업 연간 보고서', 'NPORT-P': '펀드 보유 내역', '11-K': '임직원 연금 보고서', 'SD': '분쟁광물 보고',
        'SCHEDULE 13G': '대량 보유 보고', 'SCHEDULE 13D': '대량 보유 보고(경영 참여)', 'ARS': '주주용 연차 보고서', 'PX14A6G': '주주 제안 안내', '25-NSE': '상장 폐지 통지', 'CORRESP': 'SEC와 주고받은 서신', 'UPLOAD': 'SEC와 주고받은 서신',
        'S-3ASR': '증권 신고서', 'PRE 14A': '주주총회 안건(예비)', 'N-PX': '의결권 행사 내역', 'NT 10-K': '연간 보고서 지연 신고', 'NT 10-Q': '분기 보고서 지연 신고', 'SC TO-I': '자사주 공개매수', '40-F': '해외기업 연간 보고서',
        '8-A12B': '증권 등록', 'CERT': '상장 승인서', 'N-30D': '펀드 주주 보고서', 'N-CSR': '펀드 주주 보고서', 'N-CSRS': '펀드 반기 보고서', '13F-NT': '기관 보유 보고' };
    const formLabel = (form) => RS_FORMS[form] || (/\/A$/.test(form) && RS_FORMS[form.slice(0, -2)] ? RS_FORMS[form.slice(0, -2)] + ' (정정)' : /^424B/.test(form) ? '증권 발행 설명서' : /^FWP/.test(form) ? '증권 발행 안내' : '');
    // 증권사마다 다른 등급 표기를 매수·보유·매도로 묶는다
    const gradeOf = (g) => /sell|underperform|underweight|reduce|negative/i.test(g || '') ? ['매도', 'down'] : /buy|outperform|overweight|accumulate|positive|add/i.test(g || '') ? ['매수', 'up'] : ['보유', 'flat'];
    const dateText = (ts) => { const d = new Date(ts * 1000); return `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())}`; };

    function openResearch(sym) {
        sym = rsNormalize(sym);
        rsSym = sym; store.set('rsSym', sym);
        rsRecent = [sym].concat(rsRecent.filter((s) => s !== sym)).slice(0, 10);
        store.set('rsRecent', JSON.stringify(rsRecent));
        if (!onPage('research')) showPage(PAGES.findIndex((p) => p.id === 'research')); else rsLoad();
    }
