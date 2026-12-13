
    // 풍선 도움말 위치 (모든 탭 공통). 마우스 포인터 그림은 가리키는 점에서 오른쪽 아래로 뻗으므로, 큰 포인터를 써도 가려지지 않게 포인터 위쪽에 띄운다.
    // 위에 자리가 없을 때만 아래로 내리는데, 그때는 포인터 그림 높이만큼 충분히 띄운다
    function placeTip(tip, ev) {
        tip.hidden = false;
        const w = tip.offsetWidth, h = tip.offsetHeight, above = ev.clientY - h - 16;
        tip.style.left = Math.max(4, Math.min(ev.clientX - w / 2, innerWidth - w - 4)) + 'px';
        tip.style.top = (above >= 4 ? above : Math.min(innerHeight - h - 4, ev.clientY + 76)) + 'px';
    }
    // title로 붙여 둔 설명도 같은 풍선으로 보여준다. 브라우저 기본 풍선은 포인터 바로 아래에 떠서 큰 포인터 그림에 가려진다
    const hint = { el: null, timer: 0, at: null };
    function hintHide() { clearTimeout(hint.timer); hint.el = null; $('hint-tip').hidden = true; }
    document.addEventListener('mouseover', (ev) => {
        const el = ev.target.closest ? ev.target.closest('[title], [data-tip]') : null;
        if (el && el.hasAttribute('title')) { const t = el.getAttribute('title'); if (t) el.dataset.tip = t; else delete el.dataset.tip; el.removeAttribute('title'); }  // 기본 풍선이 같이 뜨지 않게 옮겨 둔다 (빈 title 이면 옛 풍선도 지운다 — 11-06, 지도 상태 줄 풍선이 낡게 남았다)
        if (el === hint.el) return;
        hintHide();
        if (!el || !el.dataset.tip) return;
        hint.el = el; hint.at = ev;
        hint.timer = setTimeout(() => { if (hint.el !== el || !el.isConnected) return; $('hint-tip').textContent = el.dataset.tip; placeTip($('hint-tip'), hint.at); }, 300);
    });
    document.addEventListener('mousemove', (ev) => { if (!hint.el) return; hint.at = ev; if (!$('hint-tip').hidden) placeTip($('hint-tip'), ev); });
    document.addEventListener('mousedown', hintHide);
    document.addEventListener('mouseleave', hintHide);
    window.addEventListener('blur', hintHide);

