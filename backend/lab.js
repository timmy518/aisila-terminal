// 랩 탭의 화면. 자료 목록(왼쪽) · 차트와 결과(가운데) · 공식/구간 대조/내 공식/저장(오른쪽)을 묶는다.
// 공식 계산은 lab_formula.js(LabFormula), 그림은 lab_chart.js(LabChart)가 한다. terminal.html의 $, esc, getJSON, chips, placeTip을 같이 쓴다.
//
// 작업판(ws)의 모양 — 이 통째로 저장되고 불러와진다:
//   items   : 자료와 공식 결과. { id, var(식에서 부르는 이름 A, B…), kind: 'data' | 'formula', key 또는 expr, name, show, type, pane, axis, color }
//   logs    : 로그 축을 켠 칸. { '1l': true, '2r': true } (칸 번호 + 왼쪽 l / 오른쪽 r)
//   fns     : 커스텀 공식 정의들. '이름(a, b) = 식'
//   compare : 구간 대조 설정. { on, target, unit: 'M' | 'W' | 'D', how, mode, before, after, wins: [{ name, anchor, shift, color }], event }
//   view    : 보기 설정 (2026-10-11). { on, kind: 'scatter' | 'hist' | 'curve' | 'corr', x, y, what: 'value' | 'ret', bins, curve: 'A=0.25, B=2…', dates: '2026-10-10, …', vars: 'A, B, C' }
//   붙여 넣은 자료는 items에 series: { t, v }를 같이 둔다 (key는 'paste:이름'). 서버에서 받지 않는다
const Lab = (() => {
    'use strict';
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

    // ---------------------------------------------------------------- 자료 받기와 공식 계산
    async function fetchSeries(key) {
        if (data.has(key) || key.startsWith('paste:')) return;
        try {
            const res = await fetch('/api/mkt/lab/series?key=' + encodeURIComponent(key), { cache: 'no-store' });
            if (!res.ok) { let why = ''; try { why = (await res.json()).detail || ''; } catch (e) { /* 설명 없는 응답 */ } throw new Error(why === 'Not Found' ? '서버를 다시 켜야 합니다' : why || `서버 응답 ${res.status}`); }
            data.set(key, await res.json()); failed.delete(key);
        } catch (err) { failed.set(key, `받지 못했습니다 — ${err.message} (눌러서 다시 시도)`); }
    }
    // 새로 들어온 자료를 어느 칸·어느 축에 둘지 고른다: 값의 크기가 비슷한 자료끼리만 같은 축을 쓰게 한다 (나중에 왼쪽 목록에서 바꿀 수 있다)
    function scaleOf(s) {
        const step = Math.max(1, Math.floor(s.v.length / 1500)), sample = s.v.filter((v, i) => i % step === 0 && isFinite(v));
        return sample.length ? [F.stats.quantile(sample, 0.05), F.stats.quantile(sample, 0.95)] : null;
    }
    // 축: 한 칸에 왼쪽·오른쪽 몇 개든 (10-28 사용자 "3개이상의 자료추가부턴 … 하나의 창에서 다수의 지표를 겹쳐서 볼수있게끔해" · "사용자 의향에 따라 더늘어나게").
    // 자료는 첫 칸에 겹치고, 크기가 비슷한 축이 있으면 그 축을 같이 쓰고 없으면 축이 적은 쪽에 하나 더 연다 (눈금 글자는 그 자료의 색 — lab_chart.js).
    // 축 이름: 'l'·'r'(쪽의 1번째), 'l2'·'r2'…  자료마다 고르기에 '지금 쓰는 축 + 왼쪽·오른쪽 새 축'이 나와 사용자가 얼마든지 늘린다
    const axisId = (side, n) => (n <= 1 ? side : side + n), slotOf = (a) => Number(String(a).slice(1)) || 1;
    const axisLabel = (a) => (String(a)[0] === 'r' ? '오른쪽 ' : '왼쪽 ') + slotOf(a);
    const byAxis = (a, b) => slotOf(a) - slotOf(b) || (a[0] === b[0] ? 0 : a[0] === 'l' ? -1 : 1);
    function axesIn(pane, except) {  // 그 칸에서 다른 자료가 쓰는 축들 (안쪽부터)
        return [...new Set(ws.items.filter((x) => x !== except && x.show && x.pane === pane && F.isSeries(valueOf(x))).map((x) => x.axis || 'l'))].sort(byAxis);
    }
    function freshAxes(pane, except) {  // 그 칸에서 새로 열 축: [축이 적은 쪽 먼저, 다른 쪽]
        const used = axesIn(pane, except), top = (side) => used.filter((a) => a[0] === side).reduce((m, a) => Math.max(m, slotOf(a)), 0);
        const l = axisId('l', top('l') + 1), r = axisId('r', top('r') + 1);
        return top('l') <= top('r') ? [l, r] : [r, l];
    }
    function fitsAxis(it, mine, pane, axis) {  // 그 축에 이미 있는 자료와 함께 그려도 어느 한쪽이 납작해지지 않는가
        const there = ws.items.filter((x) => x !== it && x.show && x.pane === pane && (x.axis || 'l') === axis && F.isSeries(valueOf(x))).map((x) => scaleOf(valueOf(x))).filter(Boolean);
        if (!there.length) return 'empty';
        const lo = Math.min(mine[0], ...there.map((r) => r[0])), hi = Math.max(mine[1], ...there.map((r) => r[1])), least = Math.min(mine[1] - mine[0], ...there.map((r) => r[1] - r[0]));
        return least > 0 && (hi - lo) / least <= 4 ? 'alike' : '';
    }
    function axisIn(it, mine, pane) {  // 그 칸에서 같이 쓸 축(크기가 비슷한 축) → 없으면 새 축
        return axesIn(pane, it).find((a) => fitsAxis(it, mine, pane, a) === 'alike') || freshAxes(pane, it)[0];
    }
    function place(it, s) {
        const mine = scaleOf(s);
        if (!mine) return;
        if (it.kind === 'data') { it.pane = 1; it.axis = axisIn(it, mine, 1); return; }  // 자료: 늘 첫 칸에 겹친다 (축은 필요한 만큼)
        for (const pane of [1, 2, 3, 4]) for (const axis of ['l', 'r']) {  // 공식 결과: 예전처럼 — 첫 칸 자료와 크기가 다르면 아래 칸으로
            const fit = fitsAxis(it, mine, pane, axis);
            if (fit === 'alike' || (fit === 'empty' && pane > 1)) { it.pane = pane; it.axis = axis; return; }
        }
    }
    function axisChoices(it) {  // 자료 하나의 축 고르기: 그 칸에서 쓰는 왼쪽 축들 · 왼쪽 새 축 · 쓰는 오른쪽 축들 · 오른쪽 새 축
        const used = [...new Set(axesIn(it.pane || 1, it).concat([it.axis || 'l']))].sort(byAxis), top = (side) => used.filter((a) => a[0] === side).reduce((m, a) => Math.max(m, slotOf(a)), 0);
        return ['l', 'r'].flatMap((side) => used.filter((a) => a[0] === side).map((a) => [a, axisLabel(a)]).concat([[axisId(side, top(side) + 1), axisLabel(axisId(side, top(side) + 1)) + ' (새 축)']]));
    }
    function moveToPane(it, pane) {  // 칸을 바꾸면 그 칸에서 맞는 축을 고른다 (그대로 두면 다른 자료와 한 축에 겹쳐 납작해질 수 있다)
        it.pane = pane;
        const v = valueOf(it), mine = F.isSeries(v) ? scaleOf(v) : null;
        if (mine) it.axis = axisIn(it, mine, pane);
    }
    function addData(key, name) {
        key = key.trim();
        if (!/^[a-z]{2,8}:.+/.test(key)) { msg = "자료 이름은 '소스:코드' 꼴입니다 (예: fred:GS10, yahoo:^KS11)"; renderCatalog(); return; }
        if (ws.items.some((it) => it.key === key)) return;
        const it = { id: nextId(), var: nextVar(), kind: 'data', key, name: name || key, show: true, type: 'line', pane: 1, axis: 'l', color: nextColor() };
        ws.items.push(it); msg = '';
        refresh();
        return fetchSeries(key).then(() => { const s = data.get(key); if (s) { if (it.name === key) it.name = s.name; place(it, s); } refresh(); });
    }
    function addFormula(expr, name) {
        F.parse(expr);  // 문법이 틀리면 여기서 오류가 난다
        if (editing) { const it = ws.items.find((x) => x.id === editing); if (it) { it.expr = expr; if (name) it.name = name; } editing = null; }
        else {
            const it = { id: nextId(), var: nextVar(), kind: 'formula', expr, name: name || expr, show: true, type: 'line', pane: 2, axis: 'l', color: nextColor() };
            ws.items.push(it);
            compute();
            if (F.isSeries(values.get(it.id))) place(it, values.get(it.id));
        }
        refresh();
    }
    function compute() {
        values.clear(); errors.clear();
        const env = { vars: new Map(), fns: new Map() };
        ws.fns.forEach((text) => { try { const d = F.parseDefinition(text); env.fns.set(d.name, d); } catch (e) { /* 저장된 정의가 깨졌으면 건너뛴다 */ } });
        ws.items.forEach((it) => { if (it.kind === 'data' && data.has(it.key)) env.vars.set(it.var, { ...data.get(it.key), name: it.name }); });
        // 공식은 서로를 부를 수 있으므로, 계산되는 것부터 차례로 풀어 간다
        let todo = ws.items.filter((it) => it.kind === 'formula');
        for (let pass = 0; todo.length && pass <= ws.items.length; pass++) {
            const waiting = [];
            todo.forEach((it) => {
                try { const v = F.run(it.expr, env); if (F.isSeries(v)) v.name = it.name; values.set(it.id, v); env.vars.set(it.var, v); errors.delete(it.id); }
                catch (e) { errors.set(it.id, e.message); if (/이라는 자료가 없습니다/.test(e.message)) waiting.push(it); }
            });
            if (waiting.length === todo.length) break;
            todo = waiting;
        }
        return env;
    }
    function refresh() { compute(); renderItems(); renderBar(); redraw(); renderResults(); renderSide(); save(); }

    // ---------------------------------------------------------------- 왼쪽: 자료 목록과 자료 고르기
    function renderItems() {
        el('lab-count').textContent = `${ws.items.length}개`;
        // 내 자료 목록(위)과 자료 고르기(아래)를 같이 보인다 (10-28 사용자 "자료칸쪽에 추가랑 목록이 상호간 전환하게끔 되어있는데 둘다 동시에 볼수있게끔해" — 전엔 '＋ 추가'·'← 목록'으로 바꿔 봤다)
        const pending = ws.items.some((x) => x.kind === 'data' && !data.has(x.key) && !failed.has(x.key));
        el('lab-items').innerHTML = ws.items.map((it) => {
            const v = valueOf(it), isS = F.isSeries(v);
            let err = it.kind === 'data' ? failed.get(it.key) : errors.get(it.id);
            if (err && pending && it.kind === 'formula' && /자료가 없습니다/.test(err)) err = '';  // 쓰는 자료가 아직 오는 중이다
            const ctl = isS ? `<div class="ctl"><label><input type="checkbox" data-a="show" ${it.show ? 'checked' : ''}> 보임</label>`
                + `<select data-a="type" title="그리는 모양">${TYPES.map(([id, name]) => `<option value="${id}"${it.type === id ? ' selected' : ''}>${name}</option>`).join('')}</select>`
                + (it.type === 'candle' ? `<select data-a="candle" title="봉 하나가 나타내는 기간">${CANDLES.map(([id, name]) => `<option value="${id}"${(it.candle || '') === id ? ' selected' : ''}>${id ? name : `원래 주기 (${FREQ_NAME[F.freqOf(v)]})`}</option>`).join('')}</select>` : '')
                + `<select data-a="pane" title="어느 칸에 그릴지 (같은 칸이면 겹쳐진다)">${[1, 2, 3, 4].map((n) => `<option value="${n}"${it.pane === n ? ' selected' : ''}>${n}칸</option>`).join('')}</select>`
                + `<select data-a="axis" title="값을 읽는 축 — 단위가 다른 자료도 한 칸에 겹쳐 본다. '새 축'을 고르면 축이 하나 더 생긴다 (몇 개든)">${axisChoices(it).map(([id, name]) => `<option value="${id}"${(it.axis || 'l') === id ? ' selected' : ''}>${name}</option>`).join('')}</select></div>` : '';
            const info = isS ? `<small style="color:var(--text-dim)">${v.t.length ? F.dayText(v.t[0]).slice(0, 7) + '~' : ''}</small>` : typeof v === 'number' ? `<span class="val">${num(v)}</span>` : F.isTable(v) ? '<span class="val">표</span>' : '';
            return `<div class="lab-item${it.show || !isS ? '' : ' off'}" data-id="${it.id}"><div class="top"><button type="button" class="dot" data-a="color" style="background:${it.color}" title="색 바꾸기"></button><span class="var">${esc(it.var)}</span>`
                + `<span class="name" title="${esc(it.kind === 'data' ? it.key : it.expr)}">${esc(it.name)}</span>${info}<button type="button" class="x" data-a="del" title="지우기">✕</button></div>`
                + (it.kind === 'formula' ? `<div class="expr" data-a="edit" title="눌러서 식 고치기">= ${esc(it.expr)}</div>` : '') + ctl
                + (isS && it.type === 'candle' ? `<div class="note">${esc(candleNote(v, it.candle))}</div>` : '')
                + (err ? `<div class="err"${it.kind === 'data' ? ' data-a="retry" style="cursor:pointer"' : ''}>${esc(err)}</div>` : v === undefined ? '<div class="expr">받는 중...</div>' : '') + '</div>';
        }).join('') || '<div class="empty">아직 자료가 없습니다.<br>아래 "자료 추가"에서 지수·금리·환율 같은 자료를 고르세요.<br>고른 자료는 A, B, C… 이름으로 공식에서 부릅니다.</div>';
    }
    function renderCatalog() {
        if (!catOpen) return;
        const countries = catalog ? [...new Set(catalog.groups.map((g) => g.country))] : [];
        const rows = (list) => list.map((r) => r.key ? `<button type="button" class="lab-pick" data-key="${esc(r.key)}" data-name="${esc(r.name)}"><span class="t">${esc(r.name)}</span><small>${esc(r.note || (r.freq ? `${r.freq} · ${r.from}~` : r.key))}</small></button>`
            : `<button type="button" class="lab-pick" data-set="${esc(r.dataset)}"><span class="t">${esc(r.name)}</span><small>${esc(r.note || '')} ▸</small></button>`).join('');
        let body;
        if (found) body = `<h4>${esc(found.title)} <button type="button" class="chip" data-a="back">닫기</button></h4>` + (rows(found.rows) || '<div class="empty">찾은 것이 없습니다</div>');
        else if (!catalog) body = '<div class="empty">자료 목록을 불러오는 중...</div>';
        else body = catalog.groups.filter((g) => !catCountry || g.country === catCountry).map((g) => `<h4>${esc(g.country)} · ${esc(g.kind)}</h4>` + rows(g.items)).join('');
        el('lab-catbox').innerHTML = `<div class="lab-bar"><input type="text" id="lab-find" placeholder="이름으로 찾기 (예: samsung, 금리)" style="flex:1" value="${esc(el('lab-find') ? el('lab-find').value : '')}"></div>`
            + `<div class="lab-bar"><input type="text" id="lab-key" placeholder="코드 직접 넣기: fred:GS10, yahoo:^KS11, fin:AAPL/quarterlyTotalRevenue" style="flex:1"><button type="button" class="act" data-a="key">추가</button></div>`
            + `<div class="lab-bar" title="기업 재무: Yahoo가 주는 분기 5개·연 4개까지만 옵니다"><input type="text" id="lab-fin-sym" placeholder="기업 재무: 종목 (AAPL, 005930.KS)" style="width:38%"><select id="lab-fin-item">${FIN_ITEMS.map(([k, v]) => `<option value="${k}">${v}</option>`).join('')}</select><select id="lab-fin-per"><option value="quarterly">분기</option><option value="annual">연</option></select><button type="button" class="act" data-a="fin">추가</button></div>`
            + `<details class="lab-bar" style="display:block"><summary style="cursor:pointer;color:var(--text-dim);font-size:11px">자료 붙여 넣기 (날짜와 값을 한 줄에 하나씩 — 엑셀에서 두 열을 복사해 붙여도 됩니다)</summary>`
            + `<textarea id="lab-paste" spellcheck="false" placeholder="2026-01-31,123.4&#10;2026-02-28,125.0&#10;(쉼표·탭·공백으로 나눔, 2026-01이나 2026 같은 기간도 됨, 머리글 줄은 건너뜀)" style="width:100%;height:90px;margin-top:4px"></textarea>`
            + `<div class="lab-bar" style="border:0;padding:4px 0 0"><input type="text" id="lab-paste-name" placeholder="자료 이름" style="flex:1"><button type="button" class="act" data-a="paste">자료로 추가</button></div></details>`
            + (msg ? `<div class="lab-bar" style="color:var(--text-down);font-size:11px">${esc(msg)}</div>` : '')
            + `<div class="lab-bar">${[''].concat(countries).map((c) => `<button type="button" class="chip${c === catCountry ? ' on' : ''}" data-country="${esc(c)}">${c || '전체'}</button>`).join('')}</div><div id="lab-cat">${body}</div>`;
    }
    let findTimer = 0;
    function onCatalogInput(ev) {
        if (ev.target.id !== 'lab-find') return;
        clearTimeout(findTimer);
        const q = ev.target.value.trim();
        if (q.length < 2) { if (found) { found = null; renderCatalog(); el('lab-find').focus(); } return; }
        el('lab-cat').innerHTML = '<div class="empty">찾는 중...</div>';
        findTimer = setTimeout(async () => {
            try { const res = await getJSON('/api/mkt/lab/search?q=' + encodeURIComponent(q)); found = { title: `"${q}" 찾은 결과`, rows: res.rows }; } catch (e) { found = { title: '찾기에 실패했습니다', rows: [] }; }
            renderCatalog(); const box = el('lab-find'); box.focus(); box.setSelectionRange(box.value.length, box.value.length);
        }, 450);
    }
    async function onCatalogClick(ev) {
        const key = ev.target.closest('[data-key]'), set = ev.target.closest('[data-set]'), country = ev.target.closest('[data-country]'), act = ev.target.closest('[data-a]');
        if (key) { addData(key.dataset.key, key.dataset.name); renderItems(); }  // 고르기 칸은 그대로 열어 둔다 (찾은 결과도 남겨 이어서 고를 수 있게)
        else if (set) { found = { title: `${set.dataset.set} 불러오는 중...`, rows: [] }; renderCatalog(); try { const res = await getJSON('/api/mkt/lab/dataset?code=' + encodeURIComponent(set.dataset.set)); found = { title: `${set.dataset.set}의 계열 (앞 40개)`, rows: res.rows }; } catch (e) { found = { title: '계열 목록을 받지 못했습니다', rows: [] }; } renderCatalog(); }
        else if (country) { catCountry = country.dataset.country; found = null; renderCatalog(); }
        else if (act && act.dataset.a === 'back') { found = null; renderCatalog(); }
        else if (act && act.dataset.a === 'key') { const k = el('lab-key').value; if (k.trim()) { addData(k); if (!msg) { el('lab-key').value = ''; renderItems(); } } }
        else if (act && act.dataset.a === 'fin') { const sym = el('lab-fin-sym').value.trim().toUpperCase(), item = el('lab-fin-item').value, per = el('lab-fin-per').value; if (!sym) { msg = '종목을 적어 주세요'; return renderCatalog(); } addData(`fin:${sym}/${per}${item}`, `${sym} ${FIN_ITEMS.find((f) => f[0] === item)[1]} (${per === 'annual' ? '연' : '분기'})`); renderItems(); }
        else if (act && act.dataset.a === 'paste') addPasted(el('lab-paste').value, el('lab-paste-name').value.trim());
    }
    // 붙여 넣은 글을 자료로: 줄마다 '날짜 값' (쉼표·탭·공백·세미콜론으로 나뉨). 값의 쉼표(1,234)는 뺀다. 날짜순으로 정렬하고 같은 날짜는 뒤의 것
    function addPasted(text, name) {
        const rows = new Map(); let bad = 0;
        text.split(/\r?\n/).forEach((line) => {
            const parts = line.trim().split(/[\t;]+|,\s*|\s+/).filter(Boolean); if (parts.length < 2) return;
            let day; try { day = F.toDay(parts[0]); } catch (e) { bad++; return; }
            const v = Number(parts.slice(1).join('').replace(/,/g, '').replace(/%$/, '')); if (!isFinite(v)) { bad++; return; }
            rows.set(day, v);
        });
        if (!rows.size) { msg = bad ? '읽은 줄이 없습니다 — 날짜 뒤에 값을 두세요 (예: 2026-01-31,123.4)' : '붙여 넣은 내용이 없습니다'; return renderCatalog(); }
        const t = [...rows.keys()].sort((a, b) => a - b), s = { t, v: t.map((d) => rows.get(d)) };
        const key = 'paste:' + (name || `붙여넣기 ${ws.items.filter((it) => it.key && it.key.startsWith('paste:')).length + 1}`);
        if (ws.items.some((it) => it.key === key)) { msg = '같은 이름의 붙여 넣은 자료가 있습니다'; return renderCatalog(); }
        const it = { id: nextId(), var: nextVar(), kind: 'data', key, name: key.slice(6), show: true, type: 'line', pane: 1, axis: 'l', color: nextColor(), series: s };
        data.set(key, s); ws.items.push(it); place(it, s); msg = ''; el('lab-paste').value = ''; el('lab-paste-name').value = '';
        refresh();
    }
    function onItems(ev) {
        const row = ev.target.closest('.lab-item'), a = ev.target.dataset.a;
        if (!row || !a) return;
        const it = ws.items.find((x) => x.id === Number(row.dataset.id));
        if (!it) return;
        if (ev.type === 'click') {
            if (a === 'del') { ws.items = ws.items.filter((x) => x !== it); if (editing === it.id) editing = null; }
            else if (a === 'color') it.color = COLORS[(COLORS.indexOf(it.color) + 1) % COLORS.length];
            else if (a === 'retry') { failed.delete(it.key); refresh(); fetchSeries(it.key).then(() => { if (data.has(it.key)) place(it, data.get(it.key)); refresh(); }); return; }
            else if (a === 'edit') { editing = it.id; side = 'formula'; picked = null; renderSideTabs(); renderSide(); const box = el('lab-expr'); if (box) { box.value = it.expr; el('lab-expr-name').value = it.name; box.focus(); } return; }
            else return;
        } else {
            if (a === 'show') it.show = ev.target.checked; else if (a === 'type') it.type = ev.target.value; else if (a === 'candle') it.candle = ev.target.value; else if (a === 'pane') moveToPane(it, Number(ev.target.value)); else if (a === 'axis') it.axis = ev.target.value; else return;
        }
        refresh();
    }

    // ---------------------------------------------------------------- 가운데: 차트
    function panesInUse() { return [...new Set(ws.items.filter((it) => it.show && F.isSeries(valueOf(it))).map((it) => it.pane))].sort(); }
    function renderBar() {
        const c = ws.compare, v = ws.view && ws.view.on, vk = v && VIEWS.find((x) => x[0] === ws.view.kind);
        el('lab-sub').textContent = v ? `보기 · ${vk ? vk[1] : ''}${ws.view.kind === 'corr' ? ' (표는 아래에)' : ''}` : c.on ? '구간 대조 · 가로축은 기준일부터 지난 기간' : '휠로 확대·축소, 끌어서 이동, 두 번 누르면 전체';
        el('lab-period').style.display = el('lab-logs').style.display = c.on || (v && ws.view.kind !== 'corr') ? 'none' : '';
        const axes = (n) => axesIn(n), nameOf = axisLabel;
        el('lab-logs').innerHTML = (panesInUse().length ? '<label>로그 축</label>' : '') + panesInUse().map((n) => axes(n).map((s) => `<button type="button" class="chip${ws.logs[n + s] ? ' on' : ''}" data-log="${n + s}" `
            + `title="${n}칸의 ${nameOf(s)} 축을 로그 눈금으로 (0 이하의 값은 그려지지 않는다)">${n}칸${axes(n).length > 1 ? ' ' + nameOf(s) : ''}</button>`).join('')).join('');
    }
    // 봉: 어떤 자료든 봉으로 그릴 수 있다. 시가·고가·저가가 있는 자료(Yahoo)는 그 값을 쓰고, 값 하나만 있는 자료(FRED 등과 공식 결과)는
    // 앞 값을 시가로 삼아 '앞 값 → 이번 값'의 봉을 만든다. 봉 기간을 주·월·분기·연으로 고르면 그 기간의 첫 시가·최고·최저·마지막 값으로 묶는다
    const hasOhlc = (s) => !!(s.o && s.h && s.l), coarser = (s, period) => !!period && FREQ_ORDER[period] > FREQ_ORDER[F.freqOf(s)];
    const bucketOf = (period, day) => (period === 'W' ? weekKey(day) : period === 'M' ? monthKey(day) : period === 'Q' ? Math.floor(monthKey(day) / 3) : Math.floor(monthKey(day) / 12));
    function candlesOf(s, period) {
        const real = hasOhlc(s), group = coarser(s, period), ok = (x) => typeof x === 'number' && isFinite(x), out = { t: [], v: [], o: [], h: [], l: [] };
        let prev = NaN, key = null;
        s.t.forEach((day, i) => {
            const close = s.v[i];
            if (!ok(close)) return;
            const usable = (x) => ok(x) && (x > 0 || close <= 0);  // 가격 자료에서 0으로 온 시가·저가는 빈값으로 본다
            const open = real && usable(s.o[i]) ? s.o[i] : ok(prev) ? prev : close;
            const high = Math.max(open, close, real && ok(s.h[i]) ? s.h[i] : -Infinity), low = Math.min(open, close, real && usable(s.l[i]) ? s.l[i] : Infinity);
            const k = group ? bucketOf(period, day) : null, n = out.t.length - 1;
            if (group && k === key) { out.v[n] = close; if (high > out.h[n]) out.h[n] = high; if (low < out.l[n]) out.l[n] = low; }  // 묶은 봉은 그 기간의 첫 날 자리에 둔다
            else { out.t.push(day); out.v.push(close); out.o.push(open); out.h.push(high); out.l.push(low); key = k; }
            prev = close;
        });
        return out;
    }
    function candleNote(s, period) {
        const unit = coarser(s, period) ? CANDLES.find((c) => c[0] === period)[1] : `${FREQ_NAME[F.freqOf(s)]}봉`;
        const kept = period && !coarser(s, period) ? ` · 자료가 ${FREQ_NAME[F.freqOf(s)]} 단위라 더 잘게는 못 나눕니다` : '';
        return hasOhlc(s) ? `${unit} · 시가·고가·저가는 자료의 값${kept}` : `${unit} · 값이 하나뿐인 자료라 시가는 앞 값, 고가·저가는 그 사이의 값으로 만든 봉${kept}`;
    }
    function drawn(it) {  // 차트에 넘길 한 줄
        const s = valueOf(it), base = { name: `${it.var} ${it.name}`, color: it.color, type: it.type, axis: it.axis };
        if (it.type !== 'candle') return { ...base, x: s.t, y: s.v };
        const k = candlesOf(s, it.candle);
        return { ...base, name: base.name + (coarser(s, it.candle) ? ` (${CANDLES.find((c) => c[0] === it.candle)[1]})` : ''), x: k.t, y: k.v, o: k.o, h: k.h, l: k.l };
    }
    function redraw() {
        if (ws.view && ws.view.on) { cmp = viewBuild(); if (cmp.spec) { chart.set(cmp.spec, false); return; } }
        else if (ws.compare.on) { cmp = compareBuild(); chart.set(cmp.spec, false); return; }
        else cmp = null;
        const used = panesInUse();
        chart.set({ xMode: 'date', panes: used.map((n, i) => ({ weight: i === 0 && used.length > 1 ? 2 : 1, log: Object.fromEntries(axesIn(n).map((a) => [a, !!ws.logs[n + a]])),
            series: ws.items.filter((it) => it.show && it.pane === n && F.isSeries(valueOf(it))).map(drawn) })) }, true);
    }
    function setPeriod(years) {
        if (!chart.xs.length) return;
        if (!years) return chart.fit();
        const end = chart.xs[chart.xs.length - 1];
        chart.setRange(end - Math.round(years * 365.25), end);
    }
    function onHover(info, ev) {
        const tip = el('map-tip');
        if (!info || !info.rows.length) { tip.hidden = true; return; }
        tip.innerHTML = `<b style="color:var(--text-accent)">${esc(info.label)}</b>` + info.rows.map((r) => `<br><span style="color:${r.color}">■</span> ${esc(r.name)} ${esc(r.text)}`).join('');
        placeTip(tip, ev);
    }

    // ---------------------------------------------------------------- 가운데 아래: 숫자·표 결과
    function tableHtml(tb, cap) {
        const cell = (v) => (typeof v === 'number' ? num(v) : esc(String(v == null ? '' : v)));
        return `<div class="cap">${esc(cap || tb.title || '')}</div><table><thead><tr>${tb.cols.map((c) => `<th>${esc(String(c))}</th>`).join('')}</tr></thead><tbody>${tb.rows.map((r) => `<tr>${r.map((v) => `<td>${cell(v)}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
    }
    function renderResults() {
        let html = '';
        if (((ws.view && ws.view.on) || ws.compare.on) && cmp) html += cmp.html;
        const nums = ws.items.filter((it) => typeof valueOf(it) === 'number');
        if (nums.length) html += tableHtml({ cols: ['이름', '값', '식'], rows: nums.map((it) => [`${it.var} ${it.name}`, valueOf(it), it.expr]) }, '숫자 결과');
        ws.items.filter((it) => F.isTable(valueOf(it))).forEach((it) => { html += tableHtml(valueOf(it), `${it.var} ${it.name}`); });
        el('lab-results').innerHTML = html;
        el('lab-results').style.display = html ? '' : 'none';
    }

    // ---------------------------------------------------------------- 오른쪽: 공식 목록
    function renderSideTabs() { chips('lab-side', SIDES, side, (v) => { side = v; renderSide(); }); }
    const varOptions = (current) => seriesItems().map((it) => `<option value="${esc(it.var)}"${it.var === current ? ' selected' : ''}>${esc(it.var)} ${esc(it.name)}</option>`).join('');
    function userFns() { return ws.fns.map((text) => { try { const d = F.parseDefinition(text); return { id: d.name, ko: d.name, cat: '내 공식', desc: `= ${d.body}`, params: d.params.map((p) => ({ type: 'x', name: p })), user: true }; } catch (e) { return null; } }).filter(Boolean); }
    function renderSide() {
        const box = el('lab-sidebox');
        if (side === 'compare') return renderCompare(box);
        if (side === 'view') return renderView(box);
        if (side === 'mine') return renderMine(box);
        if (side === 'save') return renderSave(box);
        // 공식 목록: 분류는 그대로 두되 한 창에서 스크롤로 전부 본다 (10-28 사용자 "그 분류자체는 좋지만 하나의 창에서 스크롤해서 그냥 볼수있도록해").
        // 위의 분류 단추는 거르지 않고 그 분류 머리로 옮겨 가는 바로가기 (스크롤해도 위에 붙어 있다)
        const all = F.FUNCS.concat(userFns()), cats = [...new Set(all.map((f) => f.cat))], cat = cats.includes(renderSide.cat) ? renderSide.cat : cats[0];
        const has = seriesItems();
        const FIELDS = '#lab-expr, #lab-expr-name, #lab-pick-name, [data-p]', typed = {}, shownFor = renderSide.shown;  // 다시 그려도 적던 내용은 남긴다
        box.querySelectorAll(FIELDS).forEach((n) => { typed[n.id || 'p' + n.dataset.p] = n.value; });
        let form = '';
        if (picked) {
            const f = all.find((x) => x.id === picked);
            if (f) form = `<div class="lab-form"><div><b>${esc(f.ko)}</b>${f.user ? '' : ` <span class="desc">${esc(f.id)}</span>`}</div><div class="desc">${esc(f.desc)}</div>`
                + f.params.map((p, i) => `<div class="row"><label>${esc(p.name)}${p.optional ? ' (선택)' : ''}</label>` + (p.type === 's' ? `<select data-p="${i}">${p.optional ? '<option value="">–</option>' : ''}${varOptions(has[Math.min(i, has.length - 1)] && !p.optional ? has[Math.min(i, has.length - 1)].var : '')}</select>`
                    : p.type === 's*' ? `<input type="text" data-p="${i}" value="${esc(has.map((it) => it.var).join(', '))}" title="자료 이름을 쉼표로 나열">`
                    : `<input type="text" data-p="${i}" value="${p.type === 'x' ? esc(has[i] ? has[i].var : '') : p.def == null ? '' : esc(String(p.def))}" placeholder="${p.type === 't' && p.def == null ? '예: 2026-09-01' : p.type === 'x' ? '자료 이름 또는 숫자' : ''}">`) + '</div>').join('')
                + (f.params.some((p) => p.type === 's' || p.type === 's*') && !ws.compare.on ? '<div class="row"><label></label><label style="width:auto"><input type="checkbox" id="lab-visible"> 화면에 보이는 구간만 계산</label></div>' : '')
                + `<div class="row"><label>결과 이름</label><input type="text" id="lab-pick-name" value="${esc(f.ko)}"></div><div class="row"><label></label><button type="button" class="act" data-a="apply"${has.length ? '' : ' disabled'}>적용</button></div>`
                + (has.length ? '' : '<div class="msg">먼저 왼쪽에서 자료를 추가하세요</div>') + '<div class="msg" id="lab-pick-msg"></div></div>';
        }
        box.innerHTML = `<div class="lab-form"><div class="desc">식 직접 쓰기 — 자료는 A, B… 이름으로, 공식은 한글·영문 이름 모두 됩니다. 예: <b>이동상관(변화율(A), 변화율(B), 60)</b></div>`
            + `<textarea id="lab-expr" spellcheck="false" placeholder="A / B * 100"></textarea><div class="row"><label>결과 이름</label><input type="text" id="lab-expr-name" placeholder="비워 두면 식이 이름"></div>`
            + `<div class="row"><label></label><button type="button" class="act" data-a="expr">${editing ? '고친 식 적용' : '적용'}</button>${editing ? '<button type="button" class="chip" data-a="cancel">취소</button>' : ''}</div><div class="msg" id="lab-expr-msg"></div></div>`
            + form + `<div class="lab-bar lab-fcats">${cats.map((c) => `<button type="button" class="chip${c === cat ? ' on' : ''}" data-cat="${esc(c)}">${esc(c)}</button>`).join('')}</div>`
            + cats.map((c) => {
                const list = all.filter((f) => f.cat === c);
                return `<div class="lab-fcat" data-cathead="${esc(c)}">${esc(c)} <small>${list.length}</small></div>`
                    + list.map((f) => `<button type="button" class="lab-fn${f.id === picked ? ' on' : ''}" data-fn="${esc(f.id)}" title="${esc(f.desc)}">${esc(f.ko)}<small>${esc(f.desc.length > 34 ? f.desc.slice(0, 33) + '…' : f.desc)}</small></button>`).join('');
            }).join('');
        renderSide.shown = picked;
        box.querySelectorAll(FIELDS).forEach((n) => {
            const k = n.id || 'p' + n.dataset.p;
            if (!(k in typed) || (!n.id.startsWith('lab-expr') && shownFor !== picked)) return;
            if (n.tagName !== 'SELECT' || [...n.options].some((o) => o.value === typed[k])) n.value = typed[k];
        });
    }
    function applyPicked() {
        const all = F.FUNCS.concat(userFns()), f = all.find((x) => x.id === picked), box = el('lab-sidebox'), say = (t) => { el('lab-pick-msg').textContent = t; };
        const range = el('lab-visible') && el('lab-visible').checked && chart.xs.length ? chart.range() : null;
        const wrap = (v) => (range ? `구간(${v}, '${F.dayText(range[0])}', '${F.dayText(range[1])}')` : v), args = [];
        let skipped = false;  // 선택 입력을 비워 두고 건너뛰면, 그 뒤의 입력은 '이름=값'으로 적는다
        for (let i = 0; i < f.params.length; i++) {
            const p = f.params[i], raw = box.querySelector(`[data-p="${i}"]`).value.trim(), put = (text) => args.push(skipped ? `${p.name}=${text}` : text);
            if (!raw) { if (p.optional) { skipped = true; continue; } return say(`"${p.name}"을(를) 채워 주세요`); }
            if (p.type === 's') put(wrap(raw)); else if (p.type === 's*') args.push(...raw.split(',').map((v) => v.trim()).filter(Boolean).map(wrap)); else if (p.type === 't') put(`'${raw.replace(/'/g, '')}'`); else put(raw);
        }
        const name = el('lab-pick-name').value.trim();
        try { addFormula(`${f.ko}(${args.join(', ')})`, name === f.ko ? '' : name); } catch (e) { say(e.message); }
    }
    function onSide(ev) {
        const t = ev.target, a = t.dataset.a;
        if (t.dataset.cat) {  // 분류 단추: 거르지 않고 그 분류 머리로 스크롤 (위에 붙은 단추 줄 바로 아래로)
            const box = el('lab-sidebox'), bar = box.querySelector('.lab-fcats'), head = [...box.querySelectorAll('[data-cathead]')].find((h) => h.dataset.cathead === t.dataset.cat);
            renderSide.cat = t.dataset.cat;
            bar.querySelectorAll('[data-cat]').forEach((b) => b.classList.toggle('on', b === t));
            if (head) box.scrollTop += head.getBoundingClientRect().top - box.getBoundingClientRect().top - bar.offsetHeight;
            return;
        }
        const fn = t.closest('[data-fn]');
        if (fn) { picked = fn.dataset.fn; renderSide(); el('lab-sidebox').scrollTop = 0; return; }
        if (a === 'apply') return applyPicked();
        if (a === 'expr') { const text = el('lab-expr').value.trim(), name = el('lab-expr-name').value.trim(); if (!text) return; try { F.parse(text); el('lab-expr').value = el('lab-expr-name').value = ''; addFormula(text, name); } catch (e) { el('lab-expr-msg').textContent = e.message; } return; }
        if (a === 'cancel') { editing = null; return renderSide(); }
        if (a) onSideAction(a, t);
    }

    // ---------------------------------------------------------------- 오른쪽: 내 공식, 저장
    function renderMine(box) {
        box.innerHTML = `<div class="lab-form"><div class="desc">직접 만든 공식. <b>이름(입력1, 입력2) = 식</b> 꼴로 쓰면 공식 목록의 "내 공식"에 들어가고, 다른 식 안에서도 부를 수 있습니다.<br>예: <b>증감상관(a, b) = 상관(차분(a), 차분(b))</b></div>`
            + `<textarea id="lab-def" spellcheck="false" placeholder="내지표(x, n) = 이동평균(x, n) / 이동표준편차(x, n)"></textarea><div class="row"><label></label><button type="button" class="act" data-a="def">저장</button></div><div class="msg" id="lab-def-msg"></div></div>`
            + (ws.fns.map((text, i) => `<div class="lab-item"><div class="top"><span class="name" title="${esc(text)}">${esc(text)}</span><button type="button" class="x" data-a="undef" data-i="${i}" title="지우기">✕</button></div></div>`).join('') || '<div class="empty">아직 만든 공식이 없습니다</div>');
    }
    function renderSave(box) {
        const list = saved();
        box.innerHTML = `<div class="lab-form"><div class="desc">지금 작업판(자료·공식·차트 구성·구간 대조·내 공식)을 이름 붙여 저장합니다. 이 브라우저에 저장되며, 다른 기기로 옮기려면 파일로 내보내세요.</div>`
            + `<div class="row"><label>이름</label><input type="text" id="lab-save-name" placeholder="예: 금리 대조"><button type="button" class="act" data-a="save">저장</button></div><div class="row wrap"><button type="button" class="chip" data-a="export">파일로 내보내기</button><button type="button" class="chip" data-a="import">파일 가져오기</button><button type="button" class="chip" data-a="clear" title="지금 작업판을 비운다 (저장해 둔 것은 그대로)">새 작업판</button></div><div class="msg" id="lab-save-msg"></div></div>`
            + (Object.keys(list).map((name) => `<div class="lab-item"><div class="top"><span class="name">${esc(name)}</span><small style="color:var(--text-dim)">자료·공식 ${list[name].items.length}개</small><button type="button" class="chip" data-a="load" data-name="${esc(name)}">불러오기</button><button type="button" class="x" data-a="drop" data-name="${esc(name)}" title="지우기">✕</button></div></div>`).join('') || '<div class="empty">저장한 작업판이 없습니다</div>');
    }
    function openWorkspace(next) {
        ws = Object.assign(blank(), next); ws.compare = Object.assign(blank().compare, next.compare || {}); ws.view = Object.assign(blank().view, next.view || {});
        ws.items.forEach((it) => { if (it.series && F.isSeries(it.series)) data.set(it.key, it.series); });  // 붙여 넣은 자료는 작업판 안에 들어 있다
        editing = null; picked = null;
        refresh();
        Promise.all(ws.items.filter((it) => it.kind === 'data').map((it) => fetchSeries(it.key))).then(refresh);
    }
    function onSideAction(a, t) {
        const c = ws.compare;
        if (a === 'def') { try { const d = F.parseDefinition(el('lab-def').value); ws.fns = ws.fns.filter((x) => { try { return F.parseDefinition(x).name !== d.name; } catch (e) { return false; } }).concat([`${d.name}(${d.params.join(', ')}) = ${d.body}`]); refresh(); } catch (e) { el('lab-def-msg').textContent = e.message; } }
        else if (a === 'undef') { ws.fns.splice(Number(t.dataset.i), 1); refresh(); }
        else if (a === 'save') { const name = el('lab-save-name').value.trim(); if (!name) { el('lab-save-msg').textContent = '이름을 적어 주세요'; return; } const list = saved(); list[name] = ws; localStorage.setItem('labSaved', JSON.stringify(list)); renderSide(); }
        else if (a === 'load') openWorkspace(JSON.parse(JSON.stringify(saved()[t.dataset.name])));
        else if (a === 'drop') { const list = saved(); delete list[t.dataset.name]; localStorage.setItem('labSaved', JSON.stringify(list)); renderSide(); }
        else if (a === 'clear') openWorkspace(blank());
        else if (a === 'export') { const link = document.createElement('a'); link.href = URL.createObjectURL(new Blob([JSON.stringify(ws, null, 1)], { type: 'application/json' })); link.download = `lab-${new Date().toISOString().slice(0, 10)}.json`; link.click(); URL.revokeObjectURL(link.href); }
        else if (a === 'import') { const input = document.createElement('input'); input.type = 'file'; input.accept = '.json,application/json'; input.onchange = () => { const file = input.files[0]; if (file) file.text().then((text) => { try { const next = JSON.parse(text); if (!Array.isArray(next.items)) throw new Error(); openWorkspace(next); } catch (e) { el('lab-save-msg').textContent = '작업판 파일이 아닙니다'; } }); }; input.click(); }
        else if (a === 'win-add') { const s = F.isSeries(cmpSource()) ? cmpSource() : null; c.wins.push({ name: `구간 ${c.wins.length + 1}`, anchor: s && s.t.length ? F.dayText(s.t[Math.max(0, s.t.length - 1 - 260)]) : '', shift: 0, color: COLORS[c.wins.length % COLORS.length] }); refresh(); }
        else if (a === 'win-del') { c.wins.splice(Number(t.dataset.i), 1); refresh(); }
        else if (a === 'best') { compareBest(); refresh(); }
    }

    // ---------------------------------------------------------------- 보기 (2026-10-11): 산점도 · 분포 · 수익률곡선 · 상관행렬. 결과 표는 차트 아래에
    const byVar = (name) => { const it = ws.items.find((x) => x.var === String(name).trim()); const s = it && valueOf(it); return F.isSeries(s) ? { it, s } : null; };
    const retsOf = (s) => { const t = [], v = []; let prev = NaN; s.v.forEach((x, i) => { if (typeof x !== 'number' || !isFinite(x)) return; if (isFinite(prev) && prev !== 0) { t.push(s.t[i]); v.push((x / prev - 1) * 100); } prev = x; }); return { t, v }; };
    const asWhat = (s) => (ws.view.what === 'ret' ? retsOf(s) : s);
    function viewBuild() {
        const v = ws.view, pick = (name) => byVar(name), empty = (text) => ({ spec: { xMode: 'number', panes: [] }, html: `<div class="cap">${esc(text)}</div>` });
        if (v.kind === 'scatter') {
            const a = pick(v.x), b = pick(v.y); if (!a || !b) return empty('산점도: 오른쪽 "보기"에서 가로·세로 자료를 고르세요');
            const [xs, ys] = (() => { const A = asWhat(a.s), B = asWhat(b.s), bv = F.alignTo(A, B), x = [], y = []; A.v.forEach((val, i) => { if (isFinite(val) && isFinite(bv[i])) { x.push(val); y.push(bv[i]); } }); return [x, y]; })();
            if (xs.length < 3) return empty('산점도: 같은 날짜에 값이 있는 쌍이 3개가 안 됩니다');
            const r = F.stats.ols(ys, [xs]), lo = Math.min(...xs), hi = Math.max(...xs), corr = F.stats.pearson(xs, ys), what = v.what === 'ret' ? ' (수익률 %)' : '';
            return { spec: { xMode: 'number', xUnit: '', panes: [{ log: { l: false }, series: [{ name: `${b.it.var} ${b.it.name}${what}`, color: b.it.color, type: 'dots', axis: 'l', x: xs, y: ys }, { name: '회귀선', color: '#888', type: 'line', axis: 'l', x: [lo, hi], y: [r.beta[0] + r.beta[1] * lo, r.beta[0] + r.beta[1] * hi] }] }] },
                html: tableHtml({ cols: ['항목', '값'], rows: [['가로', `${a.it.var} ${a.it.name}${what}`], ['세로', `${b.it.var} ${b.it.name}${what}`], ['쌍의 수', xs.length], ['상관계수', corr], ['기울기', r.beta[1]], ['절편', r.beta[0]], ['결정계수', r.r2], ['기울기 유의확률', r.p[1]]] }, '산점도 · 가로축이 ' + a.it.var + ', 세로축이 ' + b.it.var) };
        }
        if (v.kind === 'hist') {
            const a = pick(v.x); if (!a) return empty('분포: 오른쪽 "보기"에서 자료를 고르세요');
            const vals = asWhat(a.s).v.filter((x) => isFinite(x)), bins = Math.max(5, Math.min(200, Math.round(v.bins) || 40)); if (vals.length < 5) return empty('분포: 값이 5개가 안 됩니다');
            const lo = Math.min(...vals), hi = Math.max(...vals), w = (hi - lo) / bins || 1, count = new Array(bins).fill(0);
            vals.forEach((x) => { count[Math.min(bins - 1, Math.floor((x - lo) / w))]++; });
            const q = (p) => F.stats.quantile(vals, p), m = F.stats.mean(vals), sd = F.stats.sd(vals), what = v.what === 'ret' ? ' (수익률 %)' : '';
            return { spec: { xMode: 'number', xUnit: '', panes: [{ log: { l: false }, series: [{ name: `${a.it.var} ${a.it.name}${what} · 빈도`, color: a.it.color, type: 'bar', axis: 'l', x: count.map((_, i) => lo + (i + 0.5) * w), y: count }] }] },
                html: tableHtml({ cols: ['항목', '값'], rows: [['관측 수', vals.length], ['평균', m], ['표준편차', sd], ['왜도', vals.length > 2 ? F.stats.mean(vals.map((x) => ((x - m) / sd) ** 3)) : NaN], ['초과첨도', vals.length > 3 ? F.stats.mean(vals.map((x) => ((x - m) / sd) ** 4)) - 3 : NaN], ['최소', lo], ['5%', q(0.05)], ['25%', q(0.25)], ['중앙값', q(0.5)], ['75%', q(0.75)], ['95%', q(0.95)], ['최대', hi]] }, `분포 · 칸 ${bins}개`) };
        }
        if (v.kind === 'curve') {
            const pairs = String(v.curve || '').split(',').map((p) => p.trim()).filter(Boolean).map((p) => { const m = p.match(/^([A-Za-z]\d*)\s*=\s*([\d.]+)$/); return m ? [m[1], Number(m[2])] : null; }).filter((p) => p && byVar(p[0])).sort((p, q) => p[1] - q[1]);
            if (pairs.length < 2) return empty('수익률곡선: 오른쪽 "보기"에서 "A=0.25, B=2, C=10"처럼 자료마다 만기(년)를 적으세요');
            const last = Math.max(...pairs.map(([n]) => { const s = byVar(n).s; return s.t[s.t.length - 1]; }));
            const want = String(v.dates || '').split(',').map((d) => d.trim()).filter(Boolean);
            const days = want.length ? want.map((d) => { try { return [d, F.toDay(d)]; } catch (e) { return null; } }).filter(Boolean) : [['최근', last], ['1달 전', last - 30], ['3달 전', last - 91], ['1년 전', last - 365]];
            const colors = ['#ffb000', '#00bfff', '#22dd66', '#b388ff', '#ff4444', '#e6d35c'];
            const rowsAt = days.map(([label, d]) => [label, pairs.map(([n]) => { const s = byVar(n).s, i = F.indexAt(s, d); return i >= 0 && d - s.t[i] <= 40 ? s.v[i] : NaN; })]);
            return { spec: { xMode: 'number', xUnit: '년', panes: [{ log: { l: false }, series: rowsAt.map(([label, ys], k) => ({ name: label, color: colors[k % colors.length], type: 'line', width: 2, axis: 'l', x: pairs.map((p) => p[1]), y: ys })) }] },
                html: tableHtml({ cols: ['시점'].concat(pairs.map(([n, y]) => `${y}년 (${n})`)).concat(['장단기 차 (끝−처음)']), rows: rowsAt.map(([label, ys]) => [label].concat(ys).concat([ys[ys.length - 1] - ys[0]])) }, '수익률곡선 · 그 날짜(또는 직전 40일 안)의 값') };
        }
        if (v.kind === 'corr') {
            const names = String(v.vars || '').split(',').map((x) => x.trim()).filter(Boolean), list = names.map(byVar).filter(Boolean);
            if (list.length < 2) return { spec: null, html: '<div class="cap">상관행렬: 오른쪽 "보기"에서 자료 이름을 쉼표로 적으세요 (예: A, B, C)</div>' };
            const S = list.map((x) => asWhat(x.s)), M = S.map((a) => S.map((b) => { const bv = F.alignTo(a, b), xs = [], ys = []; a.v.forEach((val, i) => { if (isFinite(val) && isFinite(bv[i])) { xs.push(val); ys.push(bv[i]); } }); return xs.length > 2 ? F.stats.pearson(xs, ys) : NaN; }));
            const cell = (r) => { const t = isFinite(r) ? r : 0, bg = t >= 0 ? `rgba(34,221,102,${(Math.abs(t) * 0.55).toFixed(2)})` : `rgba(255,68,68,${(Math.abs(t) * 0.55).toFixed(2)})`; return `<td style="background:${bg};text-align:center">${isFinite(r) ? r.toFixed(2) : '–'}</td>`; };
            const html = `<div class="cap">상관행렬 · ${v.what === 'ret' ? '수익률' : '값'} 기준 · 피어슨 상관계수 (초록 +, 빨강 −)</div><table><thead><tr><th></th>${list.map((x) => `<th>${esc(x.it.var)}</th>`).join('')}</tr></thead><tbody>${list.map((x, i) => `<tr><td title="${esc(x.it.name)}">${esc(x.it.var)} ${esc(x.it.name.slice(0, 14))}</td>${M[i].map(cell).join('')}</tr>`).join('')}</tbody></table>`;
            return { spec: null, html };
        }
        return empty('');
    }
    function renderView(box) {
        const v = ws.view, has = seriesItems(), opt = (cur) => `<option value="">–</option>` + varOptions(cur), what = `<select data-vw="what"><option value="value"${v.what === 'value' ? ' selected' : ''}>값</option><option value="ret"${v.what === 'ret' ? ' selected' : ''}>수익률 %</option></select>`;
        if (!v.x && has.length) v.x = has[0].var; if (!v.y && has.length > 1) v.y = has[1].var;
        let form = '';
        if (v.kind === 'scatter') form = `<div class="row"><label>가로 자료</label><select data-vw="x">${opt(v.x)}</select></div><div class="row"><label>세로 자료</label><select data-vw="y">${opt(v.y)}</select></div><div class="row"><label>무엇으로</label>${what}</div><div class="desc">같은 날짜의 두 값을 점으로 찍고 회귀선을 긋습니다. 상관·기울기·결정계수는 아래 표에.</div>`;
        else if (v.kind === 'hist') form = `<div class="row"><label>자료</label><select data-vw="x">${opt(v.x)}</select></div><div class="row"><label>무엇으로</label>${what}</div><div class="row"><label>칸 수</label><input type="number" data-vw="bins" value="${v.bins}" min="5" max="200"></div><div class="desc">값(또는 수익률)의 히스토그램. 평균·표준편차·왜도·첨도·분위수는 아래 표에.</div>`;
        else if (v.kind === 'curve') form = `<div class="row"><label>만기</label><input type="text" data-vw="curve" value="${esc(v.curve)}" placeholder="A=0.25, B=2, C=10, D=30" style="flex:1"></div><div class="row"><label>시점</label><input type="text" data-vw="dates" value="${esc(v.dates)}" placeholder="비우면 최근·1달·3달·1년 전" style="flex:1"></div><div class="desc">금리 자료마다 만기(년)를 적으면 그 시점의 곡선을 겹쳐 그립니다. 시점은 2026-10-10처럼 쉼표로 여러 개.</div>`;
        else form = `<div class="row"><label>자료들</label><input type="text" data-vw="vars" value="${esc(v.vars || has.map((it) => it.var).join(', '))}" placeholder="A, B, C" style="flex:1"></div><div class="row"><label>무엇으로</label>${what}</div><div class="desc">자료들 사이의 상관계수 표를 차트 아래에 그립니다 (차트는 그대로).</div>`;
        box.innerHTML = `<div class="lab-form"><div class="desc">자료를 다른 모양으로 봅니다. 켜면 차트가 그 보기로 바뀌고, 끄면 원래 차트로 돌아옵니다.</div>`
            + `<div class="row"><label></label><label style="width:auto"><input type="checkbox" data-vw="on" ${v.on ? 'checked' : ''}> 보기 켜기</label></div>`
            + `<div class="lab-bar" style="border:0;padding:0">${VIEWS.map(([k, name]) => `<button type="button" class="chip${v.kind === k ? ' on' : ''}" data-view="${k}">${name}</button>`).join('')}</div>${form}</div>`;
    }
    function onViewInput(ev) {
        const t = ev.target, v = ws.view;
        if (t.dataset.vw) { const k = t.dataset.vw; v[k] = t.type === 'checkbox' ? t.checked : t.type === 'number' ? Number(t.value) : t.value; if (k === 'on') refresh(); else { compute(); redraw(); renderResults(); renderBar(); save(); } }
    }

    // ---------------------------------------------------------------- 구간 대조: 같은 자료의 여러 시기(구간)를 기준일에 맞춰 겹친다
    // 가로축은 기준일부터 지난 기간(단위: 개월·주·일). 구간마다 좌우로 밀 수 있다(이동). 이동 −2면 그 곡선을 2칸 앞당긴 것이다
    const monthKey = (day) => { const d = new Date(day * 86400000); return d.getUTCFullYear() * 12 + d.getUTCMonth(); }, weekKey = (day) => Math.floor((day + 3) / 7);
    // 자료의 점은 '몇 번째 달(주)인지'로 센다: 기준일이 든 달이 0, 다음 달이 1. 날짜 대입은 날짜까지 따져 소수로 센다
    const periods = (from, to, unit) => (unit === 'D' ? to - from : unit === 'W' ? weekKey(to) - weekKey(from) : monthKey(to) - monthKey(from));
    const elapsed = (from, to, unit) => { if (unit === 'D') return to - from; if (unit === 'W') return (to - from) / 7; const a = new Date(from * 86400000), b = new Date(to * 86400000); return monthKey(to) - monthKey(from) + (b.getUTCDate() - a.getUTCDate()) / 30.4375; };
    const addPeriods = (day, n, unit) => { if (unit === 'D') return Math.round(day + n); if (unit === 'W') return Math.round(day + n * 7); const whole = Math.floor(n), d = new Date(day * 86400000); d.setUTCMonth(d.getUTCMonth() + whole); return Math.round(d.getTime() / 86400000 + (n - whole) * 30.4375); };
    const safe = (fn) => { try { const v = fn(); return typeof v === 'number' && isFinite(v) ? v : NaN; } catch (e) { return NaN; } };
    function cmpSource() {
        const it = ws.items.find((x) => x.var === ws.compare.target), s = it && valueOf(it);
        if (!F.isSeries(s)) return null;
        const order = { D: 0, W: 1, M: 2, Q: 3, A: 4 }, unit = ws.compare.unit;
        return order[F.freqOf(s)] < order[unit] ? F.run(`resample(S, '${unit}', '${ws.compare.how}')`, { vars: new Map([['S', s]]), fns: new Map() }) : s;  // 자료가 단위보다 촘촘하면 단위에 맞춰 모은다
    }
    function cmpWindow(src, win) {  // 한 구간의 점들: x(기준일부터 지난 기간 + 이동), y(값 방식에 따라 바꾼 것)
        const c = ws.compare, a = F.toDay(win.anchor), x = [], y = [], days = [];
        let base = NaN; for (let i = 0; i < src.t.length && periods(a, src.t[i], c.unit) <= 0; i++) if (isFinite(src.v[i])) base = src.v[i];  // 기준일(이 든 달·주)의 값, 없으면 그 직전 값
        src.t.forEach((d, i) => { const e = periods(a, d, c.unit); if (e < -c.before || e > c.after || !isFinite(src.v[i])) return;
            const v = c.mode === 'raw' ? src.v[i] : c.mode === 'diff' ? src.v[i] - base : c.mode === 'pct' ? (src.v[i] / base - 1) * 100 : src.v[i] / base * 100;
            if (isFinite(v)) { x.push(e + (Number(win.shift) || 0)); days.push(d); y.push(v); } });
        return { x, y, days, anchor: a };
    }
    function interp(w, at) { const n = w.x.length; if (!n || at < w.x[0] - 1e-9 || at > w.x[n - 1] + 1e-9) return NaN; let k = 0; while (k < n - 2 && w.x[k + 1] < at) k++; if (n === 1) return w.y[0]; const span = w.x[k + 1] - w.x[k]; return span ? w.y[k] + (w.y[k + 1] - w.y[k]) * (at - w.x[k]) / span : w.y[k]; }
    function cmpPair(base, other) {  // 기준 구간의 점 위치에서 두 곡선을 짝짓는다
        const x = [], a = [], b = [];
        base.x.forEach((at, i) => { const v = interp(other, at); if (isFinite(v) && isFinite(base.y[i])) { x.push(at); a.push(base.y[i]); b.push(v); } });
        const d = (arr) => arr.slice(1).map((v, i) => v - arr[i]);
        return { n: x.length, level: safe(() => F.stats.pearson(a, b)), change: x.length > 2 ? safe(() => F.stats.pearson(d(a), d(b))) : NaN, slopeA: x.length > 1 ? safe(() => F.stats.slopeOf(a, x)) : NaN, slopeB: x.length > 1 ? safe(() => F.stats.slopeOf(b, x)) : NaN };
    }
    function compareBest() {  // 기준 구간(첫 구간)과 수준 상관이 가장 높아지는 이동 폭을 찾는다. 겹치는 부분이 기준 구간의 2/3보다 적어지는 이동은 보지 않는다 (조금만 겹칠수록 상관은 우연히 높아진다)
        const c = ws.compare, src = cmpSource();
        if (!src || c.wins.length < 2) return;
        const step = c.unit === 'M' ? 0.5 : 1, reach = c.before + c.after, base = cmpWindow(src, { ...c.wins[0] }), need = Math.max(4, Math.ceil(base.x.length * 2 / 3)), s0 = Number(c.wins[0].shift) || 0;
        c.wins.slice(1).forEach((win) => { let best = null; for (let s = -reach; s <= reach + 1e-9; s += step) { const p = cmpPair(base, cmpWindow(src, { ...win, shift: s0 + s })); if (p.n >= need && isFinite(p.level) && (!best || p.level > best.r + 1e-12)) best = { s, r: p.level }; } if (best) win.shift = s0 + best.s; });
    }
    function compareBuild() {
        const c = ws.compare, src = cmpSource(), unit = UNITS[c.unit];
        if (!src || !c.wins.length) return { spec: { xMode: 'number', xUnit: unit, panes: [] }, html: '<div class="cap">구간 대조: 오른쪽의 "구간 대조"에서 대상 자료를 고르고 구간을 추가하세요</div>' };
        const wins = c.wins.filter((w) => /^\d{4}-\d{2}-\d{2}$/.test(w.anchor)).map((w) => ({ win: w, ...cmpWindow(src, w) })), base = wins[0];
        const marks = [{ x: Number(base && base.win.shift) || 0, label: '기준일', color: '#888' }], rows = [], mapRows = [];
        const slopeOf = (w) => (w.x.length > 1 ? safe(() => F.stats.slopeOf(w.y, w.x)) : NaN), baseSlope = base ? slopeOf(base) : NaN;
        wins.forEach((w, i) => {
            const pair = i ? cmpPair(base, w) : null, n = w.x.length, slope = slopeOf(w), acc = n > 3 ? safe(() => 2 * F.stats.ols(w.y, [w.x, w.x.map((v) => v * v)]).beta[2]) : NaN, reach = i ? (baseSlope - slope) / acc : NaN;
            rows.push([w.win.name, n ? `${F.dayText(w.days[0])} ~ ${F.dayText(w.days[n - 1])}` : '값 없음', n, slope, acc, pair ? pair.n : '', pair && pair.slopeA ? pair.slopeB / pair.slopeA * 100 : '', pair ? pair.level : '', pair ? pair.change : '', i ? (isFinite(reach) && reach > 0 ? reach : '–') : '']);
        });
        if (c.event && /^\d{4}-\d{2}-\d{2}$/.test(c.event) && base) {  // 기준 구간의 날짜를 다른 구간의 날짜로 옮긴다: 같은 가로 위치에 오는 날
            const at = elapsed(base.anchor, F.toDay(c.event), c.unit) + (Number(base.win.shift) || 0);
            marks.push({ x: at, label: `${c.event} (${base.win.name})`, row: 1 });
            wins.forEach((w, i) => { if (i) mapRows.push([w.win.name, F.dayText(addPeriods(w.anchor, at - (Number(w.win.shift) || 0), c.unit)), +(at - (Number(w.win.shift) || 0)).toFixed(2)]); });
        }
        const spec = { xMode: 'number', xUnit: unit, marks,
            panes: [{ log: { l: !!c.log }, series: wins.map((w) => ({ name: `${w.win.name} (${w.win.anchor}${Number(w.win.shift) ? `, 이동 ${w.win.shift}` : ''})`, color: w.win.color, type: 'line', width: 2, axis: 'l', x: w.x, y: w.y })) }] };
        let html = tableHtml({ cols: ['구간', '기간', '관측 수', `기울기 (${unit}당)`, '가속도', '겹친 관측 수', '기울기 비율 %', '수준 상관', '증감 상관', `기준 기울기에 닿기까지 (${unit})`], rows }, `구간 대조 · ${MODES.find((m) => m[0] === c.mode)[1]} · 비율과 상관은 첫 구간(기준)과 겹치는 부분으로, 닿기까지는 지금의 가속도가 이어진다고 보고 계산`);
        if (mapRows.length) html += tableHtml({ cols: ['구간', `${c.event}에 대응하는 날짜`, `그 구간 기준일부터 (${unit})`], rows: mapRows }, '날짜 대입');
        return { spec, html };
    }
    function renderCompare(box) {
        const c = ws.compare, step = c.unit === 'M' ? 0.5 : 1, reach = Math.max(12, c.before + c.after);
        if (!c.target && seriesItems().length) c.target = seriesItems()[0].var;
        box.innerHTML = `<div class="lab-form"><div class="desc">같은 자료의 서로 다른 시기를 <b>기준일</b>에 맞춰 겹칩니다. 곡선을 좌우로 밀어 보고, 기울기·상관을 비교하고, 한쪽의 날짜를 다른 쪽에 대입합니다.</div>`
            + `<div class="row"><label></label><label style="width:auto"><input type="checkbox" data-c="on" ${c.on ? 'checked' : ''}> 구간 대조 켜기 (차트가 대조 화면으로 바뀝니다)</label></div>`
            + `<div class="row"><label>대상 자료</label><select data-c="target">${varOptions(c.target)}</select></div>`
            + `<div class="row"><label>단위</label><select data-c="unit">${Object.entries(UNITS).map(([k, v]) => `<option value="${k}"${c.unit === k ? ' selected' : ''}>${v}</option>`).join('')}</select><select data-c="how" title="자료가 단위보다 촘촘할 때 모으는 방법">${[['mean', '평균으로'], ['last', '마지막 값으로']].map(([k, v]) => `<option value="${k}"${c.how === k ? ' selected' : ''}>${v}</option>`).join('')}</select></div>`
            + `<div class="row"><label>값</label><select data-c="mode">${MODES.map(([k, v]) => `<option value="${k}"${c.mode === k ? ' selected' : ''}>${v}</option>`).join('')}</select><label style="width:auto" title="0 이하의 값은 그려지지 않는다"><input type="checkbox" data-c="log" ${c.log ? 'checked' : ''}> 로그</label></div>`
            + `<div class="row"><label>기준일 앞·뒤</label><input type="number" data-c="before" value="${c.before}" min="0" title="기준일 앞으로 몇 ${UNITS[c.unit]}"><input type="number" data-c="after" value="${c.after}" min="1" title="기준일 뒤로 몇 ${UNITS[c.unit]}"></div></div>`
            + `<div class="lab-form">` + c.wins.map((w, i) => `<div class="lab-win"><div class="row"><button type="button" class="dot" data-a="win-color" data-i="${i}" style="width:10px;height:10px;border:0;background:${w.color}"></button><input type="text" data-w="name" data-i="${i}" value="${esc(w.name)}" style="flex:1"><button type="button" class="x" data-a="win-del" data-i="${i}" style="background:none;border:0;color:var(--text-dim);cursor:pointer">✕</button></div>`
                + `<div class="row"><label>기준일</label><input type="date" data-w="anchor" data-i="${i}" value="${esc(w.anchor)}"></div>`
                + `<div class="row"><label>이동 <b id="lab-shift-${i}">${Number(w.shift) || 0}</b></label><input type="range" data-w="shift" data-i="${i}" min="${-reach}" max="${reach}" step="${step}" value="${Number(w.shift) || 0}" title="곡선을 좌우로 민다. 음수면 앞당긴다"></div></div>`).join('')
            + `<div class="row"><button type="button" class="act" data-a="win-add">＋ 구간 추가</button>${c.wins.length > 1 ? '<button type="button" class="chip" data-a="best" title="첫 구간과 수준 상관이 가장 높아지는 이동 폭을 찾아 맞춘다 (겹치는 부분이 첫 구간의 2/3 이상인 범위 안에서)">가장 닮는 이동 찾기</button>' : ''}</div></div>`
            + `<div class="lab-form"><div class="desc">날짜 대입: 첫 구간의 날짜를 넣으면, 지금 겹쳐 놓은 상태에서 다른 구간의 어느 날짜에 해당하는지 계산합니다.</div><div class="row"><label>첫 구간의 날짜</label><input type="date" data-c="event" value="${esc(c.event || '')}"></div></div>`;
    }
    function onCompareInput(ev) {
        const t = ev.target, c = ws.compare;
        if (t.dataset.c) { const k = t.dataset.c; c[k] = t.type === 'checkbox' ? t.checked : t.type === 'number' ? Math.max(0, Number(t.value) || 0) : t.value; if (k === 'on' || k === 'unit') { refresh(); } else { compute(); redraw(); renderResults(); renderBar(); save(); } return; }
        if (t.dataset.w) { const w = c.wins[Number(t.dataset.i)]; if (!w) return; w[t.dataset.w] = t.dataset.w === 'shift' ? Number(t.value) : t.value; if (t.dataset.w === 'shift') el(`lab-shift-${t.dataset.i}`).textContent = w.shift; redraw(); renderResults(); save(); }
    }

    // ---------------------------------------------------------------- 시작
    function start(root) {
        root.innerHTML = `<div class="panel"><div class="panel-title">자료 <span class="sub" id="lab-count"></span></div>`
            + `<div class="panel-body" id="lab-items"></div><div class="lab-subhead">＋ 자료 추가 <small>목록에서 고르기 · 찾기 · 코드 · 붙여 넣기</small></div>`
            + `<div id="lab-catbox" style="display:flex;flex-direction:column;flex:1;min-height:0"></div></div>`
            + `<div class="panel"><div class="panel-title">랩 <span class="sub" id="lab-sub"></span></div><div class="lab-bar"><span id="lab-period"></span><span id="lab-logs"></span></div><div id="lab-chart"></div><div id="lab-results"></div></div>`
            + `<div class="panel"><div class="panel-title">도구 <span class="right" id="lab-side"></span></div><div class="lab-side" id="lab-sidebox"></div></div>`;
        chart = new LabChart(el('lab-chart'));
        chart.onHover = onHover;
        chips('lab-period', [['1', '1년'], ['3', '3년'], ['5', '5년'], ['10', '10년'], ['0', '전체']], '0', (v) => setPeriod(Number(v)));
        renderSideTabs();
        const loadCatalog = () => getJSON('/api/mkt/lab/catalog').then((c) => { catalog = c; renderCatalog(); }).catch(() => { msg = '자료 목록을 받지 못했습니다'; renderCatalog(); });
        renderCatalog(); loadCatalog();  // 자료 고르기는 처음부터 열어 둔다 (10-28)
        el('lab-items').addEventListener('click', onItems); el('lab-items').addEventListener('change', onItems);
        el('lab-catbox').addEventListener('click', onCatalogClick); el('lab-catbox').addEventListener('input', onCatalogInput);
        el('lab-catbox').addEventListener('keydown', (ev) => { if (ev.key === 'Enter' && ev.target.id === 'lab-key' && ev.target.value.trim()) { addData(ev.target.value); if (!msg) { ev.target.value = ''; renderItems(); } } });
        el('lab-logs').addEventListener('click', (ev) => { const k = ev.target.dataset.log; if (k) { ws.logs[k] = !ws.logs[k]; refresh(); } });
        el('lab-sidebox').addEventListener('click', (ev) => {
            if (ev.target.dataset.a === 'win-color') { const w = ws.compare.wins[Number(ev.target.dataset.i)]; w.color = COLORS[(COLORS.indexOf(w.color) + 1) % COLORS.length]; return refresh(); }
            if (ev.target.dataset.view) { ws.view.kind = ev.target.dataset.view; renderView(el('lab-sidebox')); if (ws.view.on) refresh(); else save(); return; }
            onSide(ev);
        });
        el('lab-sidebox').addEventListener('input', (ev) => { if (side === 'compare' && ev.target.type === 'range') onCompareInput(ev); });
        el('lab-sidebox').addEventListener('change', (ev) => { if (side === 'compare' && ev.target.type !== 'range') onCompareInput(ev); else if (side === 'view') onViewInput(ev); });
        let stored = null; try { stored = JSON.parse(localStorage.getItem('labWs') || 'null'); } catch (e) { /* 깨진 저장분은 버린다 */ }
        openWorkspace(stored && Array.isArray(stored.items) ? stored : blank());
    }
    return { start, state: () => ({ ws, data, values, errors, chart, cmp }), addData, addFormula, refresh, openWorkspace };
})();
