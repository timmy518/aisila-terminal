    // 두 줄짜리 카드를 표지 옆에: 휴대폰 폭(지진 창이 아래로 가는 폭과 같음 — 창이 아래를 덮고 위에는 지도 단추 줄이 있어 남는 높이가 적다)
    // 또는 넓은 화면이라도 지도가 좁아 지진 창 왼쪽 빈 곳이 260px이 안 될 때
    function compactNow() {
        if (window.innerWidth <= 520) return true;
        if (!box || box.offsetParent === null || !map) return false;
        return box.getBoundingClientRect().left - map.getContainer().getBoundingClientRect().left < 260;
    }
    // 카드가 지도 밖으로 잘리지 않게: 위 카드는 좌우로 밀고 위가 모자라면 아래로, 옆 카드(휴대폰 폭)는 오른쪽이 모자라면 왼쪽으로
    function placeCard() {
        if (!pin || !map) return;
        const c = pin.card, pt = map.project(pin.getLngLat()), cw = c.offsetWidth, ch = c.offsetHeight, mr0 = map.getContainer().getBoundingClientRect();
        let W = mr0.width;
        if (box && box.offsetParent !== null && window.innerWidth > 520) { const bl = box.getBoundingClientRect().left - mr0.left; if (pt.x < bl) W = Math.min(W, bl); }  // 오른쪽 지진 창에 덮이지 않게 창 왼쪽 끝까지만
        if (pin.narrow) { pin.el.classList.toggle('cl', pt.x + 22 + cw > W - 4 && pt.x - 22 - cw >= 4); return; }
        const half = cw / 2, dx = pt.x - half < 4 ? 4 - (pt.x - half) : pt.x + half > W - 4 ? (W - 4) - (pt.x + half) : 0;
        c.style.transform = `translateX(calc(-50% + ${Math.round(dx)}px))`;
        c.style.setProperty('--ax', `${Math.max(8, Math.min(cw - 8, half - dx))}px`);
        // 위가 모자라거나, 창이 닫혀 있을 때 뜨는 알림 상자와 겹치면 표지 아래로
        const mr = map.getContainer().getBoundingClientRect(), tr = toast && !toast.hidden ? toast.getBoundingClientRect() : null;
        const L = mr.left + pt.x - half + dx, T = mr.top + pt.y - 40 - ch;
        const hitsToast = !!tr && L < tr.right && L + cw > tr.left && T < tr.bottom && T + ch > tr.top;
        c.classList.toggle('below', pt.y - 40 - ch < 4 || hitsToast);
    }
