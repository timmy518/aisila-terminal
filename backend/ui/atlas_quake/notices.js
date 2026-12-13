    function showToast(cls, html) {
        if (!toast) {
            toast = document.createElement('div'); toast.id = 'jq-toast';
            toast.innerHTML = '<div class="jq-tt"></div><div class="jq-tb"><button type="button" data-a="open">지진 창 열기</button><button type="button" data-a="hide">알림 닫기</button></div>';
            toast.onclick = (e) => { const a = e.target.dataset && e.target.dataset.a; if (a === 'open' && openWin) openWin(); if (a === 'hide') { toast.dataset.hid = String(Date.now()); toast.hidden = true; } };
            root.appendChild(toast);
            const tools = root.querySelector('.at-tools'); if (tools) toast.style.top = (tools.offsetTop + tools.offsetHeight + 6) + 'px';
        }
        if (toast.dataset.hid && Date.now() - Number(toast.dataset.hid) < 60000) return;  // 닫은 뒤 1분은 다시 띄우지 않는다
        toast.hidden = false; toast.className = cls; toast.querySelector('.jq-tt').innerHTML = html;
        const ob = toast.querySelector('[data-a="open"]'); if (ob) ob.hidden = mode === 'kr';  // 지진 창은 일본 탭에만
    }
    function hideToast() { if (toast) { toast.remove(); toast = null; } }
