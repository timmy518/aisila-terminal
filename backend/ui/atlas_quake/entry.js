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
/* @include atlas_quake/pins.js */
/* @include atlas_quake/placement.js */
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
