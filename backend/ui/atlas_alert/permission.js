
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

