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
