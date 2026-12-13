    let box = null, map = null, root = null, onClose = null, openWin = null, toast = null;
    let on = false, watching = false, attached = false, folded = false, jmaTimer = 0, styleHook = null, clickHook = null, ready = () => true, autoOn = () => true;
    let quakes = [], tsunami = null, openEid = '', jmaAt = 0, jmaErr = '';
    let jmaSeen = null, tsuSeen = null, krImpact = [], mode = '', krTimer = 0, krSeen = null, lastZoom = 0, lastZoomText = '', lastZoomKind = '', pin = null;
    let kmaTsu = null, kmaSeen = null;  // 대한민국 탭: 한국 기상청 지진해일 발표(서버 /kma/tsunami) · 처음 받은 경보·주의보 열쇠(바탕 — 이미 발효 중인 것으로는 옮기지 않는다)
    const kmBetween = (a, b) => Math.hypot((a[1] - b[1]) * 111.32, (a[0] - b[0]) * 111.32 * Math.cos((a[1] + b[1]) / 2 * Math.PI / 180));  // [경도, 위도] 둘 사이 km (어림)
    const zoomed = new Map();
    const $q = (sel) => box && box.querySelector(sel);

