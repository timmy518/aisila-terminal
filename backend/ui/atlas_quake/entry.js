// 일본 기상청 지진·쓰나미 발표. 강진 모니터 중계와 속보·진도 추출은 배포본에서 끈다.
// · 기상청(気象庁) 지진 정보: 브라우저가 직접 30초마다 받는다 → 목록과 지도의 진앙 동그라미 (크기 = 규모, 색 = 최대 진도, 1시간 안의 것은 흰 테).
// · 쓰나미 (2026-10-27): 서버(jp_tsunami.py)가 정리한 기상청 경보·주의보·예보(구역별 예상 높이·도달 시각)·해안·먼바다 관측 + NOAA DART 부표 이상 감지를 30초마다
//   → 지진 창 쓰나미 칸, 창이 닫혀 있으면 알림, 경보·주의보가 새로 나오면(구역이 늘거나 높아지면) 그 해안으로 자동 확대. 지도의 구역 선·부표는 레이어(jp_tsunami·jp_dart)가 그린다.
// · 대한민국 탭: 한국 기상청 지진해일 특보·정보(공식 발표 — 맨 앞, kma.py /kma/tsunami)와 일본 동해·대한해협 쪽 쓰나미 경보/주의보를 30초마다 → 지도 위 알림 띠,
//   경보·주의보가 새로 나오면 그 해안으로 자동 확대. 한국 기상청 쪽 구역 표지는 레이어(kma_tsunami)가 그린다.
// 화면이 안 보이면(다른 탭·창을 내림, 관제 탭이 아님) 아무것도 받지 않는다.
const AtlasQuake = (() => {
    'use strict';
/* @include atlas_quake/config.js */
/* @include atlas_quake/state.js */
/* @include atlas_quake/style.js */
/* @include atlas_quake/watch.js */
/* @include atlas_quake/korea.js */
/* @include atlas_quake/korean_panel.js */
/* @include atlas_quake/dialog.js */
/* @include atlas_quake/lifecycle.js */
/* @include atlas_quake/current.js */
/* @include atlas_quake/reports.js */
/* @include atlas_quake/events.js */
/* @include atlas_quake/zoom.js */
/* @include atlas_quake/jma_zoom.js */
/* @include atlas_quake/notices.js */
/* @include atlas_quake/layers.js */
/* @include atlas_quake/overlay.js */
/* @include atlas_quake/jma.js */
/* @include atlas_quake/list.js */
/* @include atlas_quake/tsunami.js */
/* @include atlas_quake/selection.js */
/* @include atlas_quake/locations.js */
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
    // 자동 확대로 꽂을 때: 목록에서 고른 줄은 풀고(기상청 정보면 그 줄을 편다)
    function autoPin(s, eid) {
        if (!s) return;
        const was = openEid; openEid = eid || '';
        showPin(s);
        if (on && was !== openEid) renderList();
    }
    // 1초마다: 자동으로 꽂은 속보·흔들림 표지를 새 값으로 (자리·카드만)
//     function updatePin() {
//         if (!pin) return;
//         if (pin.kind === 'eew' && eew && pin.group === 'eew:' + eew.report_id) showPin(specEew(eew));
//         else if (pin.kind === 'shake' && shake && shake.event && pin.group === 'shake:' + shake.event.id) showPin(specShake(shake.event));
//     }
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

    return { open, close, watch, isOn: () => on, isWatching: () => watching };
})();
