    const F = LabFormula, fmt = LabChart.fmt;
    const COLORS = ['#ffb000', '#00bfff', '#22dd66', '#b388ff', '#ff4444', '#00ced1', '#e6d35c', '#ff8c42', '#ffffff', '#ff69b4'];
    const TYPES = [['line', '선'], ['area', '영역'], ['step', '계단'], ['bar', '막대'], ['candle', '봉'], ['dots', '점']];
    const CANDLES = [['', '원래 주기'], ['W', '주봉'], ['M', '월봉'], ['Q', '분기봉'], ['A', '연봉']], FREQ_ORDER = { D: 0, W: 1, M: 2, Q: 3, A: 4 }, FREQ_NAME = { D: '일', W: '주', M: '월', Q: '분기', A: '연' };
    const UNITS = { M: '개월', W: '주', D: '일' }, MODES = [['raw', '원값'], ['diff', '기준일 대비 차이'], ['pct', '기준일 대비 %'], ['base', '기준일 = 100']];
    const SIDES = [['formula', '공식'], ['compare', '구간 대조'], ['view', '보기'], ['mine', '내 공식'], ['save', '저장']];
    const VIEWS = [['scatter', '산점도'], ['hist', '분포'], ['curve', '수익률곡선'], ['corr', '상관행렬']];
    const FIN_ITEMS = [['TotalRevenue', '매출'], ['GrossProfit', '매출총이익'], ['OperatingIncome', '영업이익'], ['NetIncome', '순이익'], ['DilutedEPS', '희석 주당순이익'], ['EBITDA', 'EBITDA'], ['OperatingCashFlow', '영업현금흐름'], ['FreeCashFlow', '잉여현금흐름'],
        ['CapitalExpenditure', '설비투자'], ['TotalAssets', '총자산'], ['TotalLiabilitiesNetMinorityInterest', '총부채'], ['StockholdersEquity', '자기자본'], ['CashAndCashEquivalents', '현금성자산'], ['LongTermDebt', '장기부채'], ['ResearchAndDevelopment', '연구개발비']];
    const blank = () => ({ items: [], logs: {}, fns: [], compare: { on: false, target: '', unit: 'M', how: 'mean', mode: 'diff', log: false, before: 0, after: 24, wins: [], event: '' },
        view: { on: false, kind: 'scatter', x: '', y: '', what: 'ret', bins: 40, curve: '', dates: '', vars: '' } });
    let ws = blank(), chart = null, catalog = null, side = 'formula', picked = null, editing = null, catOpen = true, catCountry = '', found = null, msg = '', cmp = null;
    const data = new Map(), failed = new Map(), values = new Map(), errors = new Map();  // 받은 자료(key별), 못 받은 사유, 공식 결과(id별), 공식 오류(id별)
    const el = (id) => document.getElementById(id), num = (v, digits) => (typeof v === 'number' && isFinite(v) ? (Math.abs(v) >= 1e5 || (v !== 0 && Math.abs(v) < 1e-4) ? v.toExponential(4) : (+v.toPrecision(digits || 6)).toLocaleString('en-US', { maximumFractionDigits: 8 })) : '–');
    const seriesItems = () => ws.items.filter((it) => F.isSeries(valueOf(it)));
    const valueOf = (it) => (it.kind === 'data' ? data.get(it.key) : values.get(it.id));
    const nextVar = () => { const used = new Set(ws.items.map((it) => it.var)); for (let n = 0; ; n++) { const name = String.fromCharCode(65 + n % 26) + (n >= 26 ? Math.floor(n / 26) : ''); if (!used.has(name)) return name; } };
    const nextColor = () => COLORS.find((c) => !ws.items.some((it) => it.color === c)) || COLORS[ws.items.length % COLORS.length];
    const nextId = () => ws.items.reduce((m, it) => Math.max(m, it.id), 0) + 1;
    const save = () => { try { localStorage.setItem('labWs', JSON.stringify(ws)); } catch (e) { /* 저장 공간을 못 쓰는 환경 */ } };
    const saved = () => { try { return JSON.parse(localStorage.getItem('labSaved') || '{}'); } catch (e) { return {}; } };
