// 관제 탭 대한민국 지도의 '기상청 자료실': 기상청 API허브의 API 목록(서버의 kma_catalog.json, 658건)에서 하나를 골라 인자를 채워 불러 본다.
// 서버(kma.py)가 열쇠를 붙여 대신 부르고, 목록에 있는 API와 그 API의 인자만 받는다. 부른 만큼 하루 한도(20,000건 · 5GB)에서 나간다 — 위 줄에 오늘 쓴 양이 보인다.
// atlas.js가 처음 열 때 불러온다. terminal.html의 esc, getJSON을 같이 쓴다.
const AtlasKma = (() => {
    'use strict';
    const API = '/api/mkt/atlas/kma/';
    const KIND = { text: '표', json: '표', xml: '글', image: '그림', imgurl: '그림', file: '파일' };
    let box = null, items = null, cur = null, pick = { cat: '', q: '' }, onClose = null, onUse = null;
    const $ = (sel) => box.querySelector(sel);
    const num = (v) => Number(v).toLocaleString('en-US');
    const useText = (u) => `오늘 ${num(u.calls)} / ${num(u.limit.calls)}건 · ${(u.bytes / 1048576).toFixed(1)}MB / ${Math.round(u.limit.bytes / 1073741824)}GB · 자료실 ${num(u.lab_calls)} / ${num(u.lab.calls)}건 (1분 ${u.lab.minute}건까지)` + (u.stopped ? ' · 한도 보호로 멈춤' : '');
    function use(u) { if (!u) return; const b = $('.use'); if (b) b.textContent = useText(u); if (onUse) onUse(u); }

    function open(root, close, usage) {
        onClose = close; onUse = usage;
        if (box === root && items) return;  // 이미 차려 둔 화면: 보던 그대로
        box = root;
        box.innerHTML = `<div class="ak-bar"><b>기상청 자료실</b><span class="dim" id="ak-count"></span><span class="use"></span><button type="button" class="chip" data-a="close">닫기</button></div>`
            + `<div class="ak-body"><div class="ak-left"><div class="ak-find"><select id="ak-cat"></select><input type="text" id="ak-q" placeholder="이름·주소로 찾기 (예: 레이더, buoy, 태풍)" autocomplete="off"></div><div class="ak-list" id="ak-list"><div class="empty">목록을 받는 중...</div></div></div>`
            + `<div class="ak-right" id="ak-right"><div class="empty">왼쪽에서 API를 고르면 인자와 설명이 나옵니다.<br><br>'부르기'를 누르면 서버가 기상청 API허브를 한 번 부릅니다 (하루 한도에서 1건). 같은 인자로 2분 안에 다시 누르면 받아 둔 것을 보여 줍니다.<br><br>지도의 기상청 레이어(기온·바람·해수온·낙뢰 …)는 여기와 따로, 왼쪽 레이어 목록에서 켭니다.</div></div></div>`;
        box.onclick = click;
        $('#ak-cat').onchange = (ev) => { pick.cat = ev.target.value; list(); };
        $('#ak-q').oninput = (ev) => { pick.q = ev.target.value.trim().toLowerCase(); list(); };
        getJSON(API + 'catalog').then((body) => {
            items = body.items.map(([id, cat, sub, group, name, kind, tail]) => ({ id, cat, sub, group, name, kind, tail, hay: `${cat} ${sub} ${group} ${name} ${tail}`.toLowerCase() }));
            const cats = [...new Set(items.map((i) => i.cat))];
            $('#ak-cat').innerHTML = `<option value="">전체 분류 (${items.length})</option>` + cats.map((c) => `<option value="${esc(c)}">${esc(c)} (${items.filter((i) => i.cat === c).length})</option>`).join('');
            use(body.usage); list();
        }).catch(() => { $('#ak-list').innerHTML = '<div class="empty">목록을 받지 못했습니다. 서버(컨테이너)를 다시 켠 뒤에 쓸 수 있습니다.</div>'; });
    }

    function list() {
        if (!items) return;
        const words = pick.q.split(/\s+/).filter(Boolean);
        const rows = items.filter((i) => (!pick.cat || i.cat === pick.cat) && words.every((w) => i.hay.includes(w)));
        $('#ak-count').textContent = `${rows.length}건`;
        let last = '';
        $('#ak-list').innerHTML = rows.map((i) => {
            const head = `${i.cat} · ${i.group}`, h = head !== last ? `<h5>${esc(head)}</h5>` : ''; last = head;
            return `${h}<div class="ak-row${cur && cur.id === i.id ? ' on' : ''}" data-id="${i.id}" title="${esc(i.name)} — ${esc(i.tail)}"><span class="t">${esc(i.name === i.group ? i.tail : i.name)}</span><span class="k">${KIND[i.kind] || i.kind}</span></div>`;
        }).join('') || '<div class="empty">맞는 API가 없습니다.</div>';
    }

    // 본보기 값이 날짜·시각 꼴이면 지금으로 바꿔 채운다 (본보기는 몇 해 전 날짜다). 설명에 UTC라고 적힌 인자는 UTC로. 12자리(년월일시분)는 정시로, 시작 시각(tm1 등)은 한 시간 앞으로
    function fill(name, sample, note, now) {
        const utc = /UTC/i.test(note) && !/KST/i.test(note), base = utc ? now.utc : now.kst;
        const back = (stamp, hours) => { const d = new Date(Date.UTC(+stamp.slice(0, 4), +stamp.slice(4, 6) - 1, +stamp.slice(6, 8), +stamp.slice(8, 10)) - hours * 3600000); return d.toISOString().replace(/[-T:]/g, '').slice(0, 10); };
        const first = /^(tm1|tm_st|start|stm|sdate|tmst)$/i.test(name);
        if (/^(19|20)\d{10}$/.test(sample)) return back(base, first ? 1 : 0) + '00';
        if (/^(19|20)\d{8}$/.test(sample)) return back(base, first ? 1 : 0);
        if (/^(19|20)\d{6}$/.test(sample)) return base.slice(0, 8);
        return sample;
    }

    async function show(id) {
        const right = $('#ak-right');
        right.innerHTML = '<div class="empty">받는 중...</div>';
        let it;
        try { it = await getJSON(API + 'item/' + id); } catch (e) { right.innerHTML = '<div class="empty">이 API의 안내를 받지 못했습니다.</div>'; return; }
        cur = it; list();
        const file = it.kind === 'file';
        right.innerHTML = `<div class="ak-head"><b>${esc(it.name)}</b><span class="dim">${esc(it.cat)} · ${esc(it.sub)} · ${esc(it.group)}</span><span class="dim">${esc(it.path)} · 응답: ${KIND[it.kind] || it.kind}</span></div>`
            + `<div class="ak-params">${it.params.map(([name, sample, mean, desc]) => `<label for="ak-p-${esc(name)}">${esc(name)}</label><input type="text" id="ak-p-${esc(name)}" data-p="${esc(name)}" data-had="${sample !== '' ? 1 : 0}" value="${esc(fill(name, sample, mean + ' ' + desc, it.now))}" maxlength="80" autocomplete="off"><span class="dim" title="${esc(mean + (desc ? ' — ' + desc : ''))}">${esc(mean)}${desc ? ' — ' + esc(desc) : ''}</span>`).join('') || '<span class="dim">인자가 없습니다.</span>'}</div>`
            + `<div class="ak-acts">${file ? '' : '<button type="button" class="chip" data-a="call">부르기</button>'}<button type="button" class="chip" data-a="file" title="응답을 파일로 내려받는다 (40MB까지). 수치모델·레이더·위성의 원시 파일은 이것으로 받는다">파일 받기</button><span class="dim">지금 ${esc(it.now.kst)} KST · ${esc(it.now.utc)} UTC · 날짜 꼴 인자는 지금(정시)으로 채워 두었습니다. 빈칸으로 두면 대개 가장 새 자료입니다.</span></div>`
            + (it.outputs.length ? `<div class="ak-outs">응답 항목: ${it.outputs.map(([v, m]) => `<b>${esc(v)}</b> ${esc(m)}`).join(' · ')}</div>` : '')
            + `<div class="ak-out" id="ak-out"><span class="dim">${file ? "파일을 내려받는 API입니다. '파일 받기'를 누르면 받습니다 (받은 크기만큼 하루 용량에서 나갑니다)." : "'부르기'를 누르면 결과가 여기에 나옵니다."}</span></div>`;
    }

    function query() {
        const q = new URLSearchParams();
        box.querySelectorAll('[data-p]').forEach((inp) => { const v = inp.value.trim(); if (v !== '' || inp.dataset.had === '1') q.set(inp.dataset.p, v); });  // 본보기에 있던 인자는 빈칸이어도 보낸다 (빈칸 = 가장 새 자료인 API가 많다)
        return q;
    }
    const firstList = (x, depth) => {  // JSON 응답에서 첫 '사전의 목록'을 찾는다 (공공데이터포털 꼴: response.body.items.item)
        if (Array.isArray(x)) { if (x.length && x.every((r) => r && typeof r === 'object' && !Array.isArray(r))) return x; for (const v of x) { const f = firstList(v, depth + 1); if (f) return f; } return null; }
        if (x && typeof x === 'object' && depth < 8) for (const v of Object.values(x)) { const f = firstList(v, depth + 1); if (f) return f; }
        return null;
    };
    function grid(head, rows, total) {
        const shown = rows.slice(0, 800), width = Math.max(head.length, ...shown.map((r) => r.length));
        const cols = head.length === width ? head : Array.from({ length: width }, (_, i) => head.length && Math.abs(head.length - width) <= 1 && head[i] ? head[i] : String(i + 1));
        return `<div class="dim">${num(total)}줄${total > shown.length ? ` 가운데 앞 ${shown.length}줄` : ''}</div><table><thead><tr>${cols.map((c) => `<th>${esc(c)}</th>`).join('')}</tr></thead><tbody>`
            + shown.map((r) => `<tr>${Array.from({ length: width }, (_, i) => `<td>${esc(r[i] == null ? '' : typeof r[i] === 'object' ? JSON.stringify(r[i]) : r[i])}</td>`).join('')}</tr>`).join('') + '</tbody></table>';
    }

    async function call() {
        const out = $('#ak-out'), q = query(), id = cur.id;
        out.innerHTML = '<span class="dim">기상청을 부르는 중...</span>';
        let body;
        try { body = await getJSON(`${API}call/${id}?${q}`); } catch (e) { out.innerHTML = '<div class="ak-err">서버가 응답하지 않았습니다.</div>'; return; }
        if (!cur || cur.id !== id) return;
        use(body.usage);
        const meta = body.bytes != null ? `<div class="dim">받은 크기 ${num(body.bytes)}B${body.cut ? ' (너무 커서 앞부분만 받음)' : ''}${body.skipped && body.skipped.length ? ` · 받지 않은 인자: ${esc(body.skipped.join(', '))}` : ''}</div>` : '';
        if (body.kind === 'error') out.innerHTML = `<div class="ak-err">${esc(body.note)}</div><div class="dim">'활용신청이 필요한 API'라고 나오면 기상청 API허브에서 그 API를 활용신청해야 합니다. 그 밖에는 인자(특히 시각)를 바꿔 보세요.</div>`;
        else if (body.kind === 'image') out.innerHTML = `${meta}<img alt="" src="${API}call/${id}?${q}&_as=img">`;
        else if (body.kind === 'file') out.innerHTML = `${meta}<span class="dim">${esc(body.note || '')}</span>`;
        else if (body.kind === 'json') {
            const rows = firstList(body.data, 0), pretty = JSON.stringify(body.data, null, 1);
            if (rows) { const head = [...new Set(rows.slice(0, 50).flatMap((r) => Object.keys(r)))]; out.innerHTML = meta + grid(head, rows.map((r) => head.map((h) => r[h])), rows.length); }
            else out.innerHTML = `${meta}<pre>${esc(pretty.slice(0, 200000))}</pre>`;
        } else {
            const t = body.table, raw = `<pre>${esc(body.text.slice(0, 300000))}</pre>`;
            out.innerHTML = meta + (t && t.rows.length ? `<div class="ak-acts" style="padding-left:0"><button type="button" class="chip on" data-a="as-table">표</button><button type="button" class="chip" data-a="as-raw">원문</button></div><div id="ak-table">${grid(t.head, t.rows, t.lines)}</div><div id="ak-raw" hidden>${raw}</div>` : raw);
        }
    }

    function click(ev) {
        const row = ev.target.closest('[data-id]'), a = ev.target.dataset.a;
        if (row) return show(row.dataset.id);
        if (a === 'close' && onClose) onClose();
        else if (a === 'call' && cur) call();
        else if (a === 'file' && cur) { const link = document.createElement('a'); link.href = `${API}call/${cur.id}?${query()}&_as=file`; link.download = ''; document.body.appendChild(link); link.click(); link.remove(); }
        else if (a === 'as-table' || a === 'as-raw') { $('#ak-table').hidden = a !== 'as-table'; $('#ak-raw').hidden = a !== 'as-raw'; box.querySelectorAll('[data-a^="as-"]').forEach((b) => b.classList.toggle('on', b.dataset.a === a)); }
    }
    return { open };
})();
