// 지진 알림 — 터미널 어느 탭에 있든, 다른 창·다른 프로그램을 보고 있든 (2026-10-27 사용자 "일본이든 한국이든 각각의 기준에 따라
// 일정규모이상의 지진은 사용자가 다른창에 있더라도 알림이 뜨도록해"). terminal.html 이 처음에 한 번 불러온다.
// · 기준은 서버(quake_alerts.py)가 정한다: 한국 = 기상청 재난문자 기준(육지 규모 3.5·바다 4.0 이상, 국내 진도가 있는 국외 지진),
//   일본 = 기상청 발표(관측 최대 진도 5약 이상) + 쓰나미 주의보 이상.
// · 15초마다 /api/mkt/atlas/quake/alerts 를 묻는다. 탭이 뒤로 가도 멈추지 않게 박자는 작은 워커가 친다(브라우저가 숨은 탭의 시계를 1분으로 늦추므로).
// · 새 것이면 브라우저 알림(허용했을 때 — 다른 창에 있어도 뜬다) + 화면 오른쪽 위 알림. 누르면 관제 탭의 그 지역·그 자리로.
// · 이미 알린 것은 이 브라우저에 적어 두어(localStorage) 새로 고치거나 탭이 여럿이어도 한 번만. 터미널을 아예 닫으면 알림도 없다.
(() => {
    'use strict';
    if (window.QuakeAlert) return;
    const URL_ = '/api/mkt/atlas/quake/alerts', SEEN = 'quakeAlertSeen', ASK = 'quakeAlertAsk', EVERY = 15000, FRESH_S = 5 * 60;
    const h = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    const store = { get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* 저장 못 함 */ } } };
    let busy = false, stop = false, rules = [], first = true, box = null;

    function style() {
        if (document.getElementById('qa-style')) return;
        const s = document.createElement('style'); s.id = 'qa-style';
        s.textContent = `#qa-box { position: fixed; right: 10px; bottom: 10px; z-index: 99999; display: flex; flex-direction: column-reverse; gap: 6px; max-width: min(380px, calc(100vw - 20px)); }
#qa-box .qa { padding: 8px 10px; background: rgba(20, 20, 20, .97); border: 1px solid #ffb000; border-left-width: 5px; color: #eee; font-size: 13px; line-height: 1.5; box-shadow: 0 4px 16px rgba(0, 0, 0, .6); }
#qa-box .qa.l3 { border-color: #ff3b30; background: rgba(60, 8, 8, .97); } #qa-box .qa.l4 { border-color: #c800ff; background: rgba(45, 0, 62, .97); }
#qa-box .qa b { color: #fff; } #qa-box .qa small { color: #aaa; display: block; } #qa-box .qa .qa-b { display: flex; gap: 6px; margin-top: 5px; }
#qa-box .qa button, #qa-ask button { background: none; border: 1px solid #555; color: #ddd; font: inherit; font-size: 12px; padding: 2px 8px; cursor: pointer; }
#qa-ask { position: fixed; left: 10px; bottom: 10px; z-index: 99998; max-width: min(420px, calc(100vw - 20px)); padding: 8px 10px; background: rgba(20, 20, 20, .97); border: 1px solid #ffb000; color: #ddd; font-size: 12px; line-height: 1.5; }
#qa-ask small { color: #999; display: block; } #qa-ask .qa-b { display: flex; gap: 6px; margin-top: 5px; }`;
        document.head.appendChild(s);
    }

    // 브라우저 알림 허락 받기: 처음 한 번 작은 상자로 묻는다 (허락은 사용자가 누를 때만 물을 수 있다)
    function ask() {
        if (!('Notification' in window) || Notification.permission !== 'default' || store.get(ASK, '') === 'no' || document.getElementById('qa-ask')) return;
        style();
        const a = document.createElement('div'); a.id = 'qa-ask';
        a.innerHTML = `<b>지진 알림</b> — 다른 창에 있어도 받으려면 브라우저 알림을 허용해 주세요.<small>${rules.map(h).join('<br>')}</small><div class="qa-b"><button type="button" data-a="yes">허용</button><button type="button" data-a="no">나중에</button></div>`;
        a.onclick = (e) => {
            const k = e.target.dataset && e.target.dataset.a; if (!k) return;
            if (k === 'yes') Notification.requestPermission().finally(() => a.remove());
            else { store.set(ASK, 'no'); a.remove(); }
        };
        document.body.appendChild(a);
    }

    function go(it) {  // 관제 탭 → 그 지역 → 그 자리
        try { window.focus(); } catch (e) { /* 무시 */ }
        const tab = [...document.querySelectorAll('button')].find((b) => b.textContent.trim() === '관제' && b.offsetParent !== null);
        if (tab) tab.click();
        let n = 0;
        const t = setInterval(() => { n++; const A = typeof Atlas !== 'undefined' ? Atlas : null;  // atlas.js 의 const Atlas 는 window 에 붙지 않는다 — 이름으로 찾는다
            if ((A && A.focus && A.focus(it.region, it.lon, it.lat, it.kind === 'jp_tsunami' ? 5 : 7)) || n > 40) clearInterval(t); }, 250);
    }

    function inPage(it) {
        style();
        if (!box) { box = document.createElement('div'); box.id = 'qa-box'; document.body.appendChild(box); }
        const d = document.createElement('div'); d.className = 'qa l' + (it.level || 2);
        const when = it.ts ? new Date(it.ts * 1000).toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }) : '';
        d.innerHTML = `<b>${h(it.title)}</b><br>${h(it.body)}<small>${h(when)} 발생 · 지진 알림</small><div class="qa-b"><button type="button" data-a="go">관제에서 보기</button><button type="button" data-a="x">닫기</button></div>`;
        d.onclick = (e) => { const k = e.target.dataset && e.target.dataset.a; if (k === 'go') { go(it); d.remove(); } if (k === 'x') d.remove(); };
        box.prepend(d);
        setTimeout(() => d.remove(), (it.level >= 3 ? 15 : 5) * 60000);  // 센 것은 15분, 나머지는 5분 뒤 저절로 닫힘
    }

    function system(it) {
        if (!('Notification' in window) || Notification.permission !== 'granted') return;
        try {
            const n = new Notification(it.title, { body: it.body, tag: it.id, requireInteraction: it.level >= 3 });  // tag: 탭이 여럿이어도 같은 알림은 하나
            n.onclick = () => { go(it); n.close(); };
        } catch (e) { /* 휴대폰 브라우저 등 new Notification 이 안 되는 곳은 화면 안 알림만 */ }
    }

    async function poll() {
        if (busy || stop) return; busy = true;
        try {
            const r = await fetch(URL_, { credentials: 'same-origin', cache: 'no-store' });
            if (r.status === 401 || r.status === 403) { stop = true; return; }  // 로그인 전 화면
            if (!r.ok) return;
            const body = await r.json(); rules = body.rules || rules;
            const seen = store.get(SEEN, {}), now = Date.now() / 1000;
            for (const k of Object.keys(seen)) if (now - seen[k] > 6 * 3600) delete seen[k];
            const fresh = (body.items || []).filter((it) => !seen[it.id]);
            fresh.forEach((it) => { seen[it.id] = now; });
            store.set(SEEN, seen);
            // 처음 받을 때는 5분 안에 일어난 것만 알린다 (터미널을 막 연 때 30분 전 것까지 쏟아지지 않게)
            fresh.filter((it) => !first || now - (it.ts || now) <= FRESH_S).reverse().forEach((it) => { inPage(it); system(it); });
            first = false;
            ask();
        } catch (e) { /* 다음 차례에 */ } finally { busy = false; }
    }

    // 박자: 숨은 탭에서도 15초마다 (워커의 시계는 늦춰지지 않는다). 워커를 못 만들면 보통 시계로
    try {
        const w = new Worker(URL.createObjectURL(new Blob([`setInterval(() => postMessage(0), ${EVERY});`], { type: 'text/javascript' })));
        w.onmessage = poll;
    } catch (e) { setInterval(poll, EVERY); }
    setTimeout(poll, 3000);
    window.QuakeAlert = { poll, test: (it) => { const x = Object.assign({ id: 'test:' + Date.now(), kind: 'kr', level: 3, region: 'kr', title: '시험 알림', body: '지진 알림이 이렇게 뜹니다', ts: Date.now() / 1000 }, it || {}); inPage(x); system(x); } };
})();
