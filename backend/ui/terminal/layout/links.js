
    // 위 탭 줄과 분석 하위 탭 줄이 같이 쓴다: 숫자는 PAGES 자리, prev/next 는 위 탭 단위
    const goClick = (ev) => {
        const go = ev.target.closest('button')?.dataset.go;
        if (go === undefined) return;
        if ((ev.ctrlKey || ev.metaKey) && /^\d+$/.test(go)) return popOut(PAGES[Number(go)].id);  // Ctrl 누른 채 누르면 그 탭을 새 창으로
        if (go === 'prev' || go === 'next') return stepTop(go === 'prev' ? -1 : 1);
        showPage(Number(go));
    };
    $('pager').onclick = goClick;
    $('ana-tabs').onclick = goClick;
    // 지금 보는 탭(또는 id의 탭)을 새 창으로 연다. 주소 끝의 #탭이름을 새 창이 읽어 그 탭을 연다
    function popOut(id) {
        const w = window.open(location.pathname + '#' + (id || PAGES[pageIdx].id), '_blank', 'popup=yes,width=1400,height=900');
        if (!w) alert('팝업이 막혀 있습니다. 브라우저에서 이 사이트의 팝업을 허용해 주세요');
    }
    window.addEventListener('hashchange', () => {  // 주소 끝의 #map 같은 부분을 직접 바꿔도 따라간다
        const idx = PAGES.findIndex((p) => '#' + p.id === location.hash);
        if (idx >= 0 && idx !== pageIdx) showPage(idx);
    });
    // 단축키: 설정에서 바꿀 수 있다 (SET.keys). 글을 입력하는 칸에서는 듣지 않는다
    document.addEventListener('keydown', (ev) => {
        if ($('os-detail').open) return;
        if (setCapture) {  // 설정 창에서 단축키를 바꾸는 중: 다음에 누른 키를 담는다
            ev.preventDefault(); const text = keyText(ev); if (!text) return;
            if (text !== 'Escape') { SET.keys[setCapture] = text === 'Backspace' || text === 'Delete' ? '' : text; saveSet(); }
            setCapture = null; renderSettings(); return;
        }
        if (!$('set-overlay').hidden) { if (ev.key === 'Escape') toggleSettings(false); return; }
        if (!$('fj-overlay').hidden) { if (ev.key === 'Escape') toggleFj(false); return; }
        if (!$('map-overlay').hidden) { if (ev.key === 'Escape') toggleMap(false); return; }
        if (/^(INPUT|SELECT|TEXTAREA)$/.test(ev.target.tagName) || ev.target.isContentEditable) { if (ev.key === 'Escape') ev.target.blur(); return; }
        const text = keyText(ev); if (!text) return;
        const action = PAGES.map((p) => 'tab:' + p.id).concat(SET_KEYS.map((k) => k[0])).find((id) => keyOf(id) && keyOf(id) === text);
        if (!action) return;
        ev.preventDefault();
        runShortcut(action);
    });
