    // 지도 맞추기 여백: 지진 창이 덮는 쪽만큼 더 (지도가 너무 좁아지면 그냥 60)
    function fitPad() {
        if (!box || box.offsetParent === null) return 60;
        const m = map.getContainer().getBoundingClientRect(), b = box.getBoundingClientRect(), p = { top: 60, bottom: 60, left: 60, right: 60 };
        if (window.innerWidth > 520) { p.right = Math.max(0, m.right - b.left) + 20; p.left = Math.min(60, Math.max(10, m.width - p.right - 120)); }  // 지도가 좁으면 왼쪽 여백을 줄여서라도 창 쪽은 비운다
        else {
            p.bottom += Math.max(0, Math.min(m.bottom - b.top, m.height * 0.7));
            const t = root && root.querySelector('.at-tools'); if (t) p.top = Math.max(p.top, t.getBoundingClientRect().bottom - m.top + 10);
        }
        return p.left + p.right > m.width - 40 || p.top + p.bottom > m.height - 40 ? 60 : p;
    }
    // 지진 창이 가린 쪽을 뺀 지도 가운데로 진앙을 (넓은 화면은 창이 오른쪽 → 왼쪽 빈 곳, 위에 뜨는 카드가 보이게 조금 아래로)
    // 휴대폰 폭은 창이 아래를 덮으므로 위쪽 지도 단추 줄과 창 사이 빈 곳의 가운데로
    function freeOffset() {
        if (!box || box.offsetParent === null) return [0, 40];
        const m = map.getContainer().getBoundingClientRect(), b = box.getBoundingClientRect();
        if (window.innerWidth > 520) return [Math.max(m.left + 30, (m.left + Math.min(b.left, m.right)) / 2) - (m.left + m.width / 2), 40];  // 창이 오른쪽 (휴대폰 폭이 아닐 때 — 지진 창 CSS와 같은 기준)
        const tools = root && root.querySelector('.at-tools'), t = tools ? tools.getBoundingClientRect() : null;
        const top = t && t.bottom > m.top && t.bottom < b.top ? t.bottom : m.top, bottom = Math.min(b.top, m.bottom);
        return [0, (top + bottom) / 2 - (m.top + m.height / 2)];
    }

