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
/* @include atlas_alert/state.js */
/* @include atlas_alert/style.js */
/* @include atlas_alert/permission.js */
/* @include atlas_alert/display.js */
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
