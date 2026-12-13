// 관제 탭 대한민국 지도의 '기상청 자료실': 기상청 API허브의 API 목록(서버의 kma_catalog.json, 658건)에서 하나를 골라 인자를 채워 불러 본다.
// 서버(kma.py)가 열쇠를 붙여 대신 부르고, 목록에 있는 API와 그 API의 인자만 받는다. 부른 만큼 하루 한도(20,000건 · 5GB)에서 나간다 — 위 줄에 오늘 쓴 양이 보인다.
// atlas.js가 처음 열 때 불러온다. terminal.html의 esc, getJSON을 같이 쓴다.
const AtlasKma = (() => {
    'use strict';
/* @include atlas_kma/catalog.js */
/* @include atlas_kma/dialog.js */
/* @include atlas_kma/list.js */
/* @include atlas_kma/parameters.js */
/* @include atlas_kma/table.js */
/* @include atlas_kma/request.js */
    return { open };
})();
