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

