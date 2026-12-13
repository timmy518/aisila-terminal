// 일본 기상청 지진·쓰나미 발표. 강진 모니터 중계와 속보·진도 추출은 배포본에서 끈다.
// · 기상청(気象庁) 지진 정보: 브라우저가 직접 30초마다 받는다 → 목록과 지도의 진앙 동그라미 (크기 = 규모, 색 = 최대 진도, 1시간 안의 것은 흰 테).
// · 쓰나미 (2026-10-27): 서버(jp_tsunami.py)가 정리한 기상청 경보·주의보·예보(구역별 예상 높이·도달 시각)·해안·먼바다 관측 + NOAA DART 부표 이상 감지를 30초마다
//   → 지진 창 쓰나미 칸, 창이 닫혀 있으면 알림, 경보·주의보가 새로 나오면(구역이 늘거나 높아지면) 그 해안으로 자동 확대. 지도의 구역 선·부표는 레이어(jp_tsunami·jp_dart)가 그린다.
// · 대한민국 탭: 한국 기상청 지진해일 특보·정보(공식 발표 — 맨 앞, kma.py /kma/tsunami)와 일본 동해·대한해협 쪽 쓰나미 경보/주의보를 30초마다 → 지도 위 알림 띠,
//   경보·주의보가 새로 나오면 그 해안으로 자동 확대. 한국 기상청 쪽 구역 표지는 레이어(kma_tsunami)가 그린다.
// 화면이 안 보이면(다른 탭·창을 내림, 관제 탭이 아님) 아무것도 받지 않는다.
const AtlasQuake = (() => {
    'use strict';
/* @include atlas_quake/endpoints.js */
/* @include atlas_quake/intensity.js */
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
/* @include atlas_quake/target_zoom.js */
/* @include atlas_quake/zoom.js */
/* @include atlas_quake/jma_zoom.js */
/* @include atlas_quake/notice_content.js */
/* @include atlas_quake/notices.js */
/* @include atlas_quake/layers.js */
/* @include atlas_quake/overlay.js */
/* @include atlas_quake/jma.js */
/* @include atlas_quake/list.js */
/* @include atlas_quake/tsunami_summary.js */
/* @include atlas_quake/tsunami.js */
/* @include atlas_quake/selection.js */
/* @include atlas_quake/locations.js */
/* @include atlas_quake/pins.js */
/* @include atlas_quake/placement.js */
/* @include atlas_quake/updates.js */
/* @include atlas_quake/padding.js */
    return { open, close, watch, isOn: () => on, isWatching: () => watching };
})();
