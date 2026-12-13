    function pinHtml(s, narrow) {
        return '<button type="button" title="표지 지우기">×</button>' + (narrow ? `<b>${s.name}</b><small>${s.short}</small>`
            : `${s.tag ? `<small class="jq-tag">${s.tag}</small>` : ''}<b>${s.name}</b>${s.en ? `<small>${s.en}</small>` : ''}<div>${s.line}</div><small>${s.where} ${deg(s.lat, s.lon)}</small>`);
    }
    function showPin(s) {
        if (!s || !map || !isFinite(s.lat) || !isFinite(s.lon) || !window.maplibregl) return;
        if (pin && pin.key === s.key) return;
        const narrow = compactNow();
        if (pin && pin.group === s.group && pin.narrow === narrow) {  // 같은 지진의 새 값: 자리와 카드만 바꾼다 (고리가 다시 뛰지 않게)
            pin.setLngLat([s.lon, s.lat]); pin.card.innerHTML = pinHtml(s, narrow); pin.key = s.key; placeCard(); return;
        }
        hidePin();
        const e = document.createElement('div'); e.className = `jq-pin k-${s.kind}${narrow ? ' compact' : ''}`;
        e.innerHTML = `<i class="pulse"></i><i class="ring"></i><i class="h l"></i><i class="h r"></i><i class="v t"></i><i class="v b"></i><i class="dot"></i><div class="card">${pinHtml(s, narrow)}</div>`;
        const card = e.querySelector('.card');
        ['mousedown', 'mouseup', 'click', 'dblclick', 'touchstart', 'touchend'].forEach((n) => card.addEventListener(n, (ev) => ev.stopPropagation()));  // 카드를 눌러 지도 클릭(다른 동그라미 고르기·자동 따라가기 멈춤)이 되지 않게
        card.addEventListener('click', (ev) => { if (ev.target.closest('button')) { openEid = ''; hidePin(); renderList(); } });
        pin = new maplibregl.Marker({ element: e, anchor: 'center' }).setLngLat([s.lon, s.lat]).addTo(map);
        Object.assign(pin, { key: s.key, group: s.group, kind: s.kind, narrow, card, el: e, at: Date.now() });
        map.on('move', placeCard); placeCard();
    }
    function hidePin() { if (pin) { pin.remove(); pin = null; } if (map) map.off('move', placeCard); }
