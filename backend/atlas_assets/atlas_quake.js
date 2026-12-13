// 일본 기상청 지진·쓰나미 발표. 강진 모니터 중계와 속보·진도 추출은 배포본에서 끈다.
// · 기상청(気象庁) 지진 정보: 브라우저가 직접 30초마다 받는다 → 목록과 지도의 진앙 동그라미 (크기 = 규모, 색 = 최대 진도, 1시간 안의 것은 흰 테).
// · 쓰나미 (2026-10-27): 서버(jp_tsunami.py)가 정리한 기상청 경보·주의보·예보(구역별 예상 높이·도달 시각)·해안·먼바다 관측 + NOAA DART 부표 이상 감지를 30초마다
//   → 지진 창 쓰나미 칸, 창이 닫혀 있으면 알림, 경보·주의보가 새로 나오면(구역이 늘거나 높아지면) 그 해안으로 자동 확대. 지도의 구역 선·부표는 레이어(jp_tsunami·jp_dart)가 그린다.
// · 대한민국 탭: 한국 기상청 지진해일 특보·정보(공식 발표 — 맨 앞, kma.py /kma/tsunami)와 일본 동해·대한해협 쪽 쓰나미 경보/주의보를 30초마다 → 지도 위 알림 띠,
//   경보·주의보가 새로 나오면 그 해안으로 자동 확대. 한국 기상청 쪽 구역 표지는 레이어(kma_tsunami)가 그린다.
// 화면이 안 보이면(다른 탭·창을 내림, 관제 탭이 아님) 아무것도 받지 않는다.
const AtlasQuake = (() => {
    'use strict';
    const API = '/api/mkt/atlas/jp/quake/', QAPI = '/api/mkt/atlas/quake/', JMA = 'https://www.jma.go.jp/bosai/';
    const KAPI = '/api/mkt/atlas/kma/';  // 한국 기상청 지진해일 특보·정보 (kma.py — 대한민국 탭 알림 띠가 30초마다)
    const KMA_INFO_S = 6 * 3600, KMA_OFF_S = 30 * 60;  // 알림 띠에 둘 시간: 지진해일정보는 발표 뒤 6시간(동해 쪽 해일은 닿는 데 1시간 넘게 걸리고 몇 시간 이어진다) · 해제는 30분. 경보·주의보는 발효 중인 동안 늘
    const KMA_COLOR = { 3: '#ff2800', 2: '#faf500', 1: '#3fa9f5', 0: '#888888' };  // 경보 · 주의보 · 정보 · 해제 (지도 레이어와 같은 색)
    const EMPTY = { type: 'FeatureCollection', features: [] };
    const SHINDO = { 0: ['0', '#3d5466'], 1: ['1', '#6a8193'], 2: ['2', '#2f9fd8'], 3: ['3', '#2ebd7a'], 4: ['4', '#e2c43a'], '5-': ['5약', '#f5a623'], '5+': ['5강', '#ec7d12'], '6-': ['6약', '#e8473a'], '6+': ['6강', '#b8241b'], 7: ['7', '#9b3fb5'] };
    const RANK = ['1', '2', '3', '4', '5-', '5+', '6-', '6+', '7'];
    const TITLE = { 震度速報: '진도 속보', 震源に関する情報: '진원 정보', '震源・震度情報': '진원·진도 정보', 遠地地震に関する情報: '먼 곳의 지진 정보', 顕著な地震の震源要素更新のお知らせ: '진원 갱신', 長周期地震動に関する観測情報: '장주기 지진동 관측' };
    const PREF = ['', '홋카이도', '아오모리', '이와테', '미야기', '아키타', '야마가타', '후쿠시마', '이바라키', '도치기', '군마', '사이타마', '지바', '도쿄', '가나가와', '니가타', '도야마', '이시카와', '후쿠이', '야마나시', '나가노', '기후', '시즈오카', '아이치', '미에', '시가', '교토', '오사카', '효고', '나라', '와카야마', '돗토리', '시마네', '오카야마', '히로시마', '야마구치', '도쿠시마', '가가와', '에히메', '고치', '후쿠오카', '사가', '나가사키', '구마모토', '오이타', '미야자키', '가고시마', '오키나와'];
//     const VP = 6.0, VS = 3.5;  // km/초. P파·S파 원의 어림 속도 (얕은 지각의 평균쯤)
    const JAPAN = [120, 20, 156, 50];  // 기상청 새 지진 정보로 자동 확대하는 진원 범위 (서·남·동·북) — 먼 나라의 지진으로 일본 지도를 옮기지 않게
    const JMA_AFTER_ZOOM_S = 300;
    const h = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
//     const jst = (t) => Date.UTC(+t.slice(0, 4), +t.slice(4, 6) - 1, +t.slice(6, 8), +t.slice(8, 10) - 9, +t.slice(10, 12), +t.slice(12, 14));  // 'YYYYMMDDHHMMSS'(일본·한국 시각) → ms
//     const hhmmss = (t) => `${t.slice(8, 10)}:${t.slice(10, 12)}:${t.slice(12, 14)}`;
    const shindo = (v) => SHINDO[String(v || '').replace('弱', '-').replace('強', '+')] || null;
    const shindoText = (v) => { const s = shindo(v); return s ? s[0] : String(v || '').replace('弱', '약').replace('強', '강').replace('不明', '모름') || '–'; };
//     // 실시간 진도(계측 진도에 해당하는 값) → 기상청 진도 계급
//     const rtClass = (v) => (v == null ? null : v < 0.5 ? '0' : v < 1.5 ? '1' : v < 2.5 ? '2' : v < 3.5 ? '3' : v < 4.5 ? '4' : v < 5.0 ? '5-' : v < 5.5 ? '5+' : v < 6.0 ? '6-' : v < 6.5 ? '6+' : '7');
//     const rtBadge = (v) => { const s = SHINDO[rtClass(v)] || SHINDO[0]; return `<span class="jq-si" style="background:${s[1]}" title="실시간 진도 ${v.toFixed(1)}">${s[0]}</span>`; };
    let box = null, map = null, root = null, onClose = null, openWin = null, toast = null;
    let on = false, watching = false, attached = false, folded = false, jmaTimer = 0, styleHook = null, clickHook = null, ready = () => true, autoOn = () => true;
    let quakes = [], tsunami = null, openEid = '', jmaAt = 0, jmaErr = '';
    let jmaSeen = null, tsuSeen = null, krImpact = [], mode = '', krTimer = 0, krSeen = null, lastZoom = 0, lastZoomText = '', lastZoomKind = '', pin = null;
    let kmaTsu = null, kmaSeen = null;  // 대한민국 탭: 한국 기상청 지진해일 발표(서버 /kma/tsunami) · 처음 받은 경보·주의보 열쇠(바탕 — 이미 발효 중인 것으로는 옮기지 않는다)
    const kmBetween = (a, b) => Math.hypot((a[1] - b[1]) * 111.32, (a[0] - b[0]) * 111.32 * Math.cos((a[1] + b[1]) / 2 * Math.PI / 180));  // [경도, 위도] 둘 사이 km (어림)
    const zoomed = new Map();
    const $q = (sel) => box && box.querySelector(sel);

    function style() {
        if (document.getElementById('jq-style')) return;
        const s = document.createElement('style'); s.id = 'jq-style';
        s.textContent = `#jq-box { position: absolute; right: 6px; top: 44px; z-index: 4; width: 296px; max-width: calc(100% - 12px); max-height: calc(100% - 80px); display: flex; flex-direction: column; background: rgba(0, 0, 0, .93); border: 1px solid var(--border-dim, #333); font-size: 12px; color: var(--text, #ccc); }
#jq-box .jq-head { display: flex; align-items: center; gap: 5px; padding: 4px 6px; border-bottom: 1px solid var(--line, #222); }
#jq-box .jq-head b { flex: 1; color: var(--text-bright, #fff); font-weight: normal; } #jq-box .jq-head .dim { color: #888; font-size: 11px; }
#jq-box .jq-head button, #jq-toast button { background: none; border: 1px solid var(--border-dim, #333); color: #bbb; font: inherit; font-size: 11px; padding: 1px 6px; cursor: pointer; }
#jq-box .jq-body { overflow-y: auto; } #jq-box.folded .jq-body { display: none; }
#jq-box .jq-eew { padding: 6px; background: #5a0d0d; color: #fff; border-bottom: 1px solid #a33; line-height: 1.5; } #jq-box .jq-eew.warn { background: #8b0000; } #jq-box .jq-eew small { color: #f3c6c6; }
#jq-box .jq-det { padding: 5px 6px; background: #4a3300; color: #fff3d6; border-bottom: 1px solid #a8761a; line-height: 1.55; } #jq-box .jq-det.over { background: #2a2416; color: #cdbf9e; } #jq-box .jq-det small { color: #e7cf9a; }
#jq-box .jq-tsu { padding: 5px 6px; background: #0d2a4a; color: #e6f0ff; border-bottom: 1px solid #2b5c99; line-height: 1.5; }
#jq-box .jq-tsu.lv4 { background: #3a0050; border-color: #c800ff; } #jq-box .jq-tsu.lv3 { background: #5a0d0d; border-color: #ff2800; } #jq-box .jq-tsu.lv2 { background: #3d3800; border-color: #c9c200; } #jq-box .jq-tsu.lv0 { background: #1d2733; }
#jq-box .jq-tsu small { color: #b7cbe6; } #jq-box .jq-th { margin-top: 4px; color: #ffcf66; font-size: 11px; } #jq-box .jq-ta { font-size: 11.5px; } #jq-box .jq-ta .jq-si, #jq-toast .jq-si { min-width: 34px; }
#jq-box .jq-mon { position: relative; width: 100%; aspect-ratio: 352 / 400; background: #fff; }
#jq-box .jq-mon img { position: absolute; inset: 0; width: 100%; height: 100%; } #jq-box .jq-mon img[hidden] { display: none; }
#jq-box .jq-scale { display: flex; align-items: center; justify-content: space-between; gap: 6px; padding: 3px 6px; border-bottom: 1px solid var(--line, #222); color: #888; font-size: 11px; } #jq-box .jq-scale img { height: 14px; max-width: 60%; }
#jq-box .jq-now { padding: 4px 6px; border-bottom: 1px solid var(--line, #222); line-height: 1.55; } #jq-box .jq-now small { color: #888; } #jq-box .jq-now:empty { display: none; }
#jq-box .jq-msg { padding: 3px 6px; color: #e8a33a; font-size: 11px; } #jq-box .jq-msg:empty { display: none; }
#jq-box .jq-row { display: grid; grid-template-columns: 70px 34px 1fr; gap: 4px; align-items: center; padding: 3px 6px; border-bottom: 1px solid var(--line, #1c1c1c); cursor: pointer; } #jq-box .jq-row:hover { background: #161616; }
#jq-box .jq-row.sel { background: #1b2633; box-shadow: inset 3px 0 0 #ffb000; }
#jq-box .jq-row .t { color: #999; font-size: 11px; } #jq-box .jq-row .w { color: var(--text-bright, #eee); } #jq-box .jq-row .w small { color: #888; display: block; font-size: 10px; }
#jq-box .jq-si, #jq-toast .jq-si, .jq-pin .jq-si { display: inline-block; min-width: 28px; text-align: center; color: #000; border-radius: 2px; font-size: 11px; padding: 1px 0; }
#jq-box .jq-more { padding: 4px 8px 6px 80px; color: #aaa; font-size: 11px; line-height: 1.6; border-bottom: 1px solid var(--line, #1c1c1c); }
#jq-box .jq-sub { padding: 4px 6px; color: #888; font-size: 11px; border-bottom: 1px solid var(--line, #222); }
#jq-box .jq-src { padding: 5px 6px; color: #666; font-size: 10px; line-height: 1.5; }
#jq-toast { position: absolute; left: 6px; z-index: 4; max-width: min(330px, calc(100% - 12px)); padding: 6px 8px; background: rgba(74, 51, 0, .95); border: 1px solid #a8761a; color: #fff3d6; font-size: 12px; line-height: 1.55; }
#jq-toast.eew { background: rgba(90, 13, 13, .95); border-color: #a33; } #jq-toast.tsu { background: rgba(29, 39, 51, .96); border-color: #3fa9f5; } #jq-toast.tsu.lv4 { background: rgba(58, 0, 80, .96); border-color: #c800ff; } #jq-toast.tsu.lv3 { background: rgba(90, 13, 13, .96); border-color: #ff2800; } #jq-toast.tsu.lv2 { background: rgba(61, 56, 0, .96); border-color: #c9c200; } #jq-toast.jma { background: rgba(13, 42, 74, .95); border-color: #2b5c99; color: #e6f0ff; }
.jq-pin { width: 0; height: 0; pointer-events: none; }
.jq-pin i { position: absolute; display: block; pointer-events: none; box-sizing: border-box; }
.jq-pin .dot { left: -5px; top: -5px; width: 10px; height: 10px; border-radius: 50%; background: #ff2d2d; box-shadow: 0 0 0 2px #fff, 0 0 6px 2px rgba(0, 0, 0, .85); }
.jq-pin .ring, .jq-pin .pulse { left: -17px; top: -17px; width: 34px; height: 34px; border-radius: 50%; border: 2px solid #ffb000; }
.jq-pin .ring { box-shadow: 0 0 0 1px rgba(0, 0, 0, .75), inset 0 0 0 1px rgba(0, 0, 0, .75); } .jq-pin .pulse { animation: jqpulse 1.6s ease-out infinite; }
.jq-pin .h { top: -1px; width: 14px; height: 2px; background: #ffb000; box-shadow: 0 0 0 1px rgba(0, 0, 0, .6); } .jq-pin .h.l { left: -33px; } .jq-pin .h.r { left: 19px; }
.jq-pin .v { left: -1px; width: 2px; height: 14px; background: #ffb000; box-shadow: 0 0 0 1px rgba(0, 0, 0, .6); } .jq-pin .v.t { top: -33px; } .jq-pin .v.b { top: 19px; }
@keyframes jqpulse { from { transform: scale(1); opacity: .9; } to { transform: scale(3.2); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { .jq-pin .pulse { animation: none; opacity: 0; } }
.jq-pin .card { position: absolute; left: 0; bottom: 40px; transform: translateX(-50%); width: max-content; min-width: 150px; max-width: 240px; padding: 5px 24px 5px 8px; background: rgba(0, 0, 0, .93); border: 1px solid #ffb000; color: #eee; font-size: 12px; line-height: 1.5; pointer-events: auto; cursor: default; }
.jq-pin .card b { color: #fff; font-weight: normal; } .jq-pin .card small { display: block; color: #999; font-size: 10.5px; }
.jq-pin .card::after { content: ''; position: absolute; left: var(--ax, 50%); bottom: -7px; margin-left: -6px; border: 6px solid transparent; border-bottom: 0; border-top-color: #ffb000; }
.jq-pin .card button { position: absolute; right: 2px; top: 2px; background: none; border: 0; color: #aaa; font: inherit; font-size: 14px; line-height: 1; padding: 2px 5px; cursor: pointer; } .jq-pin .card button:hover { color: #fff; }
.jq-pin .card small.jq-tag { color: #ffcf66; font-size: 11px; }
.jq-pin.k-eew .ring, .jq-pin.k-eew .pulse { border-color: #ff3b30; } .jq-pin.k-eew .h, .jq-pin.k-eew .v { background: #ff3b30; } .jq-pin.k-eew .card { border-color: #ff3b30; background: rgba(50, 6, 6, .94); } .jq-pin.k-eew .card::after { border-top-color: #ff3b30; } .jq-pin.k-eew .card small.jq-tag { color: #ff9b94; }
.jq-pin.k-shake .ring, .jq-pin.k-shake .pulse { border-color: #ff7a1a; } .jq-pin.k-shake .h, .jq-pin.k-shake .v { background: #ff7a1a; } .jq-pin.k-shake .card { border-color: #ff7a1a; } .jq-pin.k-shake .card::after { border-top-color: #ff7a1a; } .jq-pin.k-shake .card small.jq-tag { color: #ffb27a; } .jq-pin.k-shake .dot { background: #ff7a1a; }
.jq-pin .card.below { bottom: auto; top: 40px; } .jq-pin .card.below::after { bottom: auto; top: -7px; border: 6px solid transparent; border-top: 0; border-bottom-color: #ffb000; }
.jq-pin.k-eew .card.below::after { border-bottom-color: #ff3b30; } .jq-pin.k-shake .card.below::after { border-bottom-color: #ff7a1a; }
.jq-pin.compact .card { left: 22px; bottom: auto; top: -17px; transform: none !important; min-width: 0; max-width: 150px; padding: 3px 20px 3px 6px; font-size: 11px; line-height: 1.4; } .jq-pin.compact .card::after, .jq-pin.compact .h.r { display: none; }
.jq-pin.compact.cl .card { left: auto; right: 22px; } .jq-pin.compact.cl .h.l { display: none; } .jq-pin.compact.cl .h.r { display: block; }
#jq-toast small { color: #e7cf9a; } #jq-toast.jma small { color: #b7cbe6; } #jq-toast .jq-tb { display: flex; gap: 6px; margin-top: 4px; } #jq-toast .jq-sep { border-top: 1px solid rgba(255, 255, 255, .25); margin: 5px 0; }
@media (max-width: 520px) { #jq-box { left: 6px; right: 6px; width: auto; top: auto !important; bottom: 26px; max-height: 58%; } #jq-toast { top: auto !important; bottom: 26px; } }`;
        document.head.appendChild(s);
    }

    // ---------------------------------------------------------------- 지켜보기 (일본 탭) · 창
    function watch(flag, opts) {
        if (flag) {
            map = opts.map; root = opts.root; openWin = opts.openWindow || null; if (opts.ready) ready = opts.ready; if (opts.auto) autoOn = opts.auto;
            if (opts.region === 'kr') {  // 대한민국 탭 (2026-10-27): 강진 모니터는 받지 않고 일본 동해·대한해협 쪽 쓰나미만
                if (mode === 'jp') { watching = false; if (!on) detach(); }
                mode = 'kr'; krAttach();
            } else {
                if (mode === 'kr') krDetach();
                mode = 'jp'; watching = true; attach();
            }
        } else {
            if (mode === 'kr') krDetach();
            mode = ''; watching = false;
            if (!on) detach(); else { hideToast(); }
        }
    }
    // ---------------------------------------------------------------- 대한민국 탭: 한국 기상청 지진해일 특보·정보(공식 발표 — 맨 앞) + 일본 동해·대한해협 쪽 쓰나미 경보/주의보 (30초마다)
    // 1983·1993년 동해 지진해일은 일본 쪽에서 일어나 1시간 20분~1시간 40분 뒤 울릉도·동해안에 닿았다 → 일본 기상청 발표를 한국 탭에서도 먼저 본다
    function krAttach() { style(); if (!krTimer) krTick(); }
    function krDetach() { clearTimeout(krTimer); krTimer = 0; krSeen = null; kmaSeen = null; hideToast(); }
    async function krTick() {
        krTimer = 0; if (mode !== 'kr') return;
        if (!document.hidden && mapShown()) {
            const get = (u) => fetch(u, { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null);
            const [jp, kr] = await Promise.all([get(API + 'tsunami'), get(KAPI + 'tsunami')]);  // 한국 기상청 쪽은 서버를 다시 켜기 전이면 404 → null (일본 쪽만 보인다)
            if (jp) tsunami = jp;
            if (kr && typeof kr === 'object' && 'current' in kr && !kr.loading) kmaTsu = kr;  // 서버가 막 켜져 아직 받는 중(loading)인 응답은 바탕으로 쓰지 않는다
            else if (kmaTsu && Date.now() / 1000 - (kmaTsu.now || 0) > 600) kmaTsu = null;  // 10분 넘게 못 받으면 받아 둔 발표를 띄우지 않는다
            if (mode === 'kr') { try { krZoom(); renderToast(); } catch (e) { /* 다음 차례에 */ } }
        }
        if (mode === 'kr') krTimer = setTimeout(krTick, 30000);
    }
    // 알림 띠에 둘 한국 기상청 발표: 경보·주의보는 발효 중인 동안 · 정보는 발표 뒤 KMA_INFO_S · 해제는 KMA_OFF_S (서버는 발표 뒤 24시간까지 '지금 발표'로 준다)
    function kmaShow() {
        const k = kmaTsu; if (!k || !k.current || typeof k.level !== 'number' || k.level < 0) return null;
        const age = Date.now() / 1000 - (k.issued || 0);
        return k.level >= 2 || age <= (k.level === 1 ? KMA_INFO_S : KMA_OFF_S) ? k : null;
    }
    // 한국 기상청 발표 한 덩이: 이름·발표 시각 · 경보/주의보/해제 구역(기상청 글 그대로) · 지진 · 통보문 앞부분
    function kmaHtml(k) {
        const r = k.rec || {}, m = k.msg || {};
        const zone = (t, label, lvl) => (t ? `<br>${tsuTag({ color: KMA_COLOR[lvl], lvl, height: label })} ${h(t)}` : '');
        const eq = [r.loc, r.mag != null ? 'M' + r.mag : '', r.loc ? (r.local ? '국내 지진' : '국외 지진') : ''].filter(Boolean).join(' · ');
        const ann = m.ann ? (m.ann.length > 140 ? m.ann.slice(0, 140) + '…' : m.ann) : '';
        return `<b>한국 기상청 ${h(k.label || k.kind)}</b> · ${h(k.when)} 발표` + zone(r.warn, '경보', 3) + zone(r.adv, '주의보', 2) + zone(r.warn_off, '경보 해제', 0) + zone(r.adv_off, '주의보 해제', 0)
            + (eq ? `<br><small>${h(eq)}</small>` : '') + (ann ? `<br><small>${h(ann)}</small>` : '') + `<br><small>공식 발표 · 지도의 '지진해일 특보·정보' 레이어에 구역 자리(대략)</small>`;
    }
    function krZoom() {
        let moved = false;
        if (kmaTsu) {  // 한국 기상청 경보·주의보가 새로 나오면(처음 받은 상태는 바탕) 그 해안 구역으로 — 일본 쪽보다 먼저
            const k = kmaTsu.current && kmaTsu.level >= 2 ? kmaTsu : null, kkey = k ? String(k.key || '') : '';
            const fresh = kmaSeen !== null && kkey !== '' && kkey !== kmaSeen; kmaSeen = kkey;
            if (fresh && autoOn() && mapShown()) {
                const b = k.bbox || [128.3, 34.4, 131.0, 38.7];  // 구역 자리를 못 찾았으면 한국 동해안·남동 해안
                lastZoom = Date.now(); lastZoomKind = 'tsunami'; moved = true;
                try { map.fitBounds([[b[0], b[1]], [b[2], b[3]]], { padding: 60, maxZoom: 8, duration: 1500, essential: true }); } catch (e) { /* 지도가 바뀌는 중 */ }
            }
        }
        const j = tsunami && tsunami.jma; if (!j) return;
        const keys = new Set((j.east_key || '').split('|').filter(Boolean));
        if (krSeen === null) { krSeen = keys; return; }  // 처음 받은 상태는 바탕
        const fresh = [...keys].filter((k) => !krSeen.has(k)); krSeen = keys;
        if (moved || !fresh.length || !j.east_bbox || !autoOn() || !mapShown()) return;  // 한국 기상청 특보로 방금 옮겼으면 일본 쪽으로는 옮기지 않는다
        const b = j.east_bbox, K = [128.3, 34.4, 131.0, 38.7];  // 한국 동해안·남동 해안까지 같이 보이게
        lastZoom = Date.now(); lastZoomKind = 'tsunami';
        try { map.fitBounds([[Math.min(b[0], K[0]), Math.min(b[1], K[1])], [Math.max(b[2], K[2]), Math.max(b[3], K[3])]], { padding: 60, maxZoom: 7, duration: 1500, essential: true }); } catch (e) { /* 지도가 바뀌는 중 */ }
    }
    function open(opts) {
        map = opts.map; root = opts.root; onClose = opts.close; if (opts.ready) ready = opts.ready; if (opts.auto) autoOn = opts.auto;
        if (on && box) return;
        on = true; style();
        box = document.createElement('div'); box.id = 'jq-box';
        box.innerHTML = `<div class="jq-head"><b>일본 지진·쓰나미</b><button type="button" id="jq-fold" title="창을 접고 펴기">접기</button><button type="button" id="jq-x" title="닫기 (일본 탭에 있는 동안은 자동 확대를 위해 지켜보기는 이어진다)">닫기</button></div>`
            + `<div class="jq-body"><div class="jq-tsu" id="jq-tsu" hidden></div>`
//             + `<div class="jq-mon" title="강진 모니터: 전국 관측점의 지금 흔들림(진도 환산). 1초마다 바뀐다"><img alt="" src="${API}static/base"><img alt="" id="jq-est" hidden><img alt="" id="jq-rt"><img alt="" id="jq-ps" hidden></div>`
//             + `<div class="jq-scale"><img alt="진도 눈금" src="${API}static/scale"><span><span id="jq-clock"></span> <span id="jq-lag"></span></span></div><div class="jq-now" id="jq-now"></div><div class="jq-msg" id="jq-msg"></div>`
            + `<div class="jq-sub" id="jq-sub">기상청 지진 정보를 불러오는 중...</div><div id="jq-list"></div>`
            + `<div class="jq-src">일본 기상청(気象庁) 지진·쓰나미 발표를 한국어로 옮겨 지도에 표시합니다. 강진 모니터와 긴급지진속보는 제공하지 않습니다.</div></div>`;
        root.appendChild(box);
        const tools = root.querySelector('.at-tools'); if (tools) box.style.top = (tools.offsetTop + tools.offsetHeight + 6) + 'px';
        $q('#jq-x').onclick = () => (onClose ? onClose() : close());
        $q('#jq-fold').onclick = () => { folded = !folded; box.classList.toggle('folded', folded); $q('#jq-fold').textContent = folded ? '펴기' : '접기'; };
        $q('#jq-list').onclick = (e) => { const row = e.target.closest('[data-eid]'); if (row) pickQuake(row.dataset.eid, true); };
        hideToast();
        attach();
        renderList(); renderTsunami(); paintQuakes();
        jma();
    }
    function close() {
        on = false; openEid = ''; if (pin && pin.kind === 'pick') hidePin();  // 자동 확대로 꽂은 표지는 창을 닫아도 남긴다
        if (box) box.remove();
        box = null;
        if (!watching) detach(); else { paintQuakes(); renderToast(); }
    }
    function attach() {
        style();
        if (!attached) {
            attached = true;
            styleHook = () => { if (attached) { layers(); paintAll(); } };
            map.on('styledata', styleHook); map.on('load', styleHook);
            clickHook = (e) => { const f = e.features && e.features[0]; if (f && on) pickQuake(f.properties.eid, false); };
            map.on('click', 'jq-quakes', clickHook);
            map.on('mouseenter', 'jq-quakes', pointer); map.on('mouseleave', 'jq-quakes', unpointer);
//             ['mousedown', 'touchstart', 'wheel'].forEach((n) => map.on(n, touched));  // 지도를 직접 만진 때 (자동으로 따라가기를 멈춘다)
            layers();
//             if (!ptsAsked) { ptsAsked = true; fetch(API + 'points', { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).then((d) => { if (d && Array.isArray(d.points)) { pts = d.points; paintPts(); renderShake(); } else ptsAsked = false; }).catch(() => { ptsAsked = false; }); }
            jmaTimer = setInterval(() => { if (visible()) jma(); }, 30000);
            if (!on) jma();
        }
        // if (!timer) tick();
    }
    function detach() {
        attached = false; clearInterval(jmaTimer); jmaTimer = 0;
        if (map) {
            if (styleHook) { map.off('styledata', styleHook); map.off('load', styleHook); }
            if (clickHook) map.off('click', 'jq-quakes', clickHook);
            map.off('mouseenter', 'jq-quakes', pointer); map.off('mouseleave', 'jq-quakes', unpointer);
//             ['mousedown', 'touchstart', 'wheel'].forEach((n) => map.off(n, touched));
            OURS.slice().reverse().forEach((id) => { try { if (map.getLayer(id)) map.removeLayer(id); } catch (e) { /* 지도가 바뀌는 중 */ } });
            ['jq-quakes'].forEach((id) => { try { if (map.getSource(id)) map.removeSource(id); } catch (e) { /* 지도가 바뀌는 중 */ } });
        }
        hideToast(); hidePin();
        jmaSeen = null; tsuSeen = null;  // 다시 들어오면 그때의 기상청 목록을 바탕으로 삼는다 (밖에 있던 동안의 지진으로 옮기지 않게)
    }
    const pointer = () => { map.getCanvas().style.cursor = 'pointer'; }, unpointer = () => { map.getCanvas().style.cursor = ''; };
    const winShown = () => on && box && box.offsetParent !== null;
    const mapShown = () => !!(root && root.offsetParent !== null && map && map.getContainer().offsetParent !== null);
    const visible = () => attached && !document.hidden && (winShown() || (watching && mapShown()));

    // ---------------------------------------------------------------- 강진 모니터 (1초마다): 시각 · 긴급지진속보 · 실시간 진도
//     async function tick() {
//         if (!attached) { timer = 0; return; }
//         if (ready() && !map.getSource('jq-pts')) { layers(); paintAll(); }
//         if (visible() && !busy) {
//             busy = true;
//             try {
//                 const res = await fetch(API + 'now?shake=1', { credentials: 'same-origin' });
//                 if (res.status === 401) { location.href = '/login'; return; }
//                 const body = await res.json().catch(() => ({}));
//                 if (!res.ok) throw new Error(body.detail || `HTTP ${res.status}`);
//                 fail = 0; got(body);
//             } catch (e) { fail++; if (fail > 2) msg(`강진 모니터를 받지 못했습니다 — ${e.message}`); }
//             busy = false;
//         }
//         if (attached) timer = setTimeout(tick, fail > 5 ? 5000 : 1000);
//     }
//     function swap(id, kind, t) {  // 새 그림은 다 받은 뒤에 바꾼다 (깜빡이지 않게). 아직 없는 그림이면 앞의 것을 그대로 둔다
//         const node = $q('#' + id); if (!node) return;
//         const pic = new Image();
//         pic.onload = () => { if (on && node.isConnected) { node.src = pic.src; node.hidden = false; } };
//         pic.src = `${API}img/${kind}/${t}`;
//     }
//     function got(body) {
//         const t = body.t; if (!t) return;
//         const fresh = !now || now !== t;
//         now = t;
//         if (winShown()) {
//             if (fresh) swap('jq-rt', 'rt', t);
//             $q('#jq-clock').textContent = hhmmss(t);
//             const lag = Math.round((Date.now() - jst(t)) / 1000);
//             $q('#jq-lag').textContent = lag > 8 ? `· ${lag}초 늦음` : '· 실시간';
//         }
//         if ('shake' in body) {
//             if (body.shake) { shake = body.shake; shakeAt = Date.now(); }
//             else if (Date.now() - shakeAt > 5000) shake = null;
//             shakeErr = body.shake_error || '';
//         }
//         msg(body.sync_error ? `강진 모니터 시각 맞추기: ${body.sync_error}` : shakeErr ? `실시간 진도: ${shakeErr}` : '');
//         const e = body.eew, live = e && e.is_cancel !== 'true' && e.origin_time && jst(t) - jst(e.origin_time) < 300000;  // 발생 5분 뒤까지 보여 준다
//         eew = live ? e : null;
//         if (winShown()) {
//             if (eew) { swap('jq-ps', 'ps', t); swap('jq-est', 'est', t); } else { $q('#jq-ps').hidden = true; $q('#jq-est').hidden = true; }
//             if (e && e.is_cancel === 'true') banner(`긴급지진속보가 취소됐습니다 (${h(e.region_name)})`, false);
//             else banner(eew ? eewText(eew, t) : '', eew && eew.alertflg === '警報');
//         }
//         renderShake(); paintEew(); paintPts(); autoZoom(); updatePin(); renderToast(); placeCard();  // 알림 상자가 뜨고 지는 데 맞춰 카드 자리도
//     }
//     function eewText(e, t) {
//         const sec = Math.max(0, Math.round((jst(t) - jst(e.origin_time)) / 1000));
//         return `<b>긴급지진속보 ${e.alertflg === '警報' ? '(경보)' : '(예보)'}</b> 제${h(e.report_num)}보${e.is_final === 'true' ? ' · 최종' : ''}${e.is_training === 'true' ? ' · <b>훈련</b>' : ''}<br>`
//             + `${h(e.region_name)} · M${h(e.magunitude)} · 깊이 ${h(e.depth)} · 예상 최대 진도 <b>${h(shindoText(e.calcintensity))}</b><br><small>발생 ${hhmmss(e.origin_time)} (${sec}초 전) · 지도의 파란 원 = P파, 붉은 원 = S파 (어림)</small>`;
//     }
//     function banner(text, warn) { const b = $q('#jq-eew'); if (!b) return; b.hidden = !text; b.innerHTML = text; b.classList.toggle('warn', !!warn); }
//     function msg(text) { const m = $q('#jq-msg'); if (m && m.textContent !== text) m.textContent = text; }

//     // ---------------------------------------------------------------- 실시간 진도 정보 (창)
//     const place = (i) => { const p = pts && pts[i]; return p ? `${PREF[p[2]] || ''} ${p[1]}`.trim() : `관측점 ${i}`; };
//     const eventFresh = () => shake && shake.event && now && (jst(now) - jst(shake.event.last)) / 1000 <= SHAKE_SHOW_S;
//     function eventHtml(ev) {
//         const sec = Math.max(0, Math.round((jst(now) - jst(ev.start)) / 1000)), quiet = Math.round((jst(now) - jst(ev.last)) / 1000);
//         const top = (ev.top || []).slice(0, 5).map(([i, v]) => `${rtBadge(v)} ${h(place(i))} ${v.toFixed(1)}`).join('<br>');
//         return `<b>흔들림 감지</b> ${ev.active ? '· 흔들리는 중' : `· ${quiet}초 전에 그침`} · ${hhmmss(ev.start)}부터 (${sec}초)<br>`
//             + `관측점 ${ev.n}곳 · 최대 실시간 진도 <b>${ev.level.toFixed(1)}</b> (진도 ${h(SHINDO[rtClass(ev.level)][0])})${pts && ev.top && ev.top[0] ? ' · ' + h(PREF[pts[ev.top[0][0]][2]] || '') : ''}`
//             + (top ? `<br><small>${top}</small>` : '') + `<br><small>실시간 진도의 오름으로 어림한 감지 — 공식 발표가 아님</small>`;
//     }
//     function renderShake() {
//         const n = $q('#jq-now'), d = $q('#jq-det'); if (!n) return;
//         if (!shake) { n.innerHTML = shakeErr ? '' : '<small>실시간 진도를 읽는 중...</small>'; d.hidden = true; return; }
//         const [mi, mv] = shake.max || [null, null];
//         n.innerHTML = mv == null ? '<small>실시간 진도 없음</small>'
//             : `지금 가장 센 흔들림 ${rtBadge(mv)} 실시간 진도 <b>${mv.toFixed(1)}</b> · ${h(place(mi))}<br><small>진도 1 이상 ${shake.n1}곳 / 읽은 관측점 ${shake.n}곳 · ${shake.n1 ? '지도의 점 = 진도 1 이상인 관측점' : '지금 진도 1 이상인 곳 없음'}${shake.rising && shake.rising.length ? ` · 오르는 중 ${shake.rising.length}곳` : ''}</small>`;
//         const ev = eventFresh() ? shake.event : null;
//         d.hidden = !ev; if (ev) { d.innerHTML = eventHtml(ev); d.classList.toggle('over', !ev.active); }
//     }

    // ---------------------------------------------------------------- 자동 확대 (일본 탭 · 창이 닫혀 있어도)
    function zoomTo(kind, key, text, how) {
        zoomed.set(key, Date.now()); lastZoom = Date.now(); lastZoomText = text; lastZoomKind = kind;
        if (zoomed.size > 200) zoomed.delete(zoomed.keys().next().value);
        try { how(); } catch (e) { /* 지도가 바뀌는 중 */ }
    }
    const zoomByMag = (m) => Math.max(4.8, Math.min(7.2, 8.0 - 0.5 * (parseFloat(m) || 4)));
//     function autoZoom() {
//         if (!visible() || !mapShown() || !autoOn()) return;  // 레이어 목록의 '지진 자동 확대'를 끄면 옮기지 않는다 (알림은 그대로)
//         if (eew) {  // 긴급지진속보: 처음 받았을 때와 경보로 바뀌었을 때 진앙으로
//             const lat = parseFloat(eew.latitude), lon = parseFloat(eew.longitude), key = 'eew:' + eew.report_id, wkey = key + ':warn';
//             if (isFinite(lat) && isFinite(lon)) {
//                 const text = `긴급지진속보 ${eew.alertflg === '警報' ? '(경보)' : '(예보)'} · ${eew.region_name} · M${eew.magunitude}`;
//                 if (!zoomed.has(key)) { eewAt = [lon, lat]; zoomTo('eew', key, text, () => map.flyTo({ center: [lon, lat], zoom: zoomByMag(eew.magunitude), offset: freeOffset(), duration: 1500, essential: true })); autoPin(specEew(eew)); }
//                 else if (eew.alertflg === '警報' && !zoomed.has(wkey)) { zoomTo('eew', wkey, text, () => map.flyTo({ center: [lon, lat], zoom: Math.max(4.8, zoomByMag(eew.magunitude) - 0.5), offset: freeOffset(), duration: 1500, essential: true })); autoPin(specEew(eew)); }
//             }
//         }
//         const ev = shake && shake.event;
//         if (ev && ev.active) {
//             const b = ev.bbox, key = 'shake:' + ev.id, text = `흔들림 감지 · ${pts && ev.top && ev.top[0] ? PREF[pts[ev.top[0][0]][2]] || '' : ''} · 최대 실시간 진도 ${ev.level.toFixed(1)}`;
//             const pl = pin && pin.kind !== 'pick' ? pin.getLngLat() : null;  // 자동으로 꽂은 표지(속보 진앙 등)도 화면에 들게
//             const box2 = [[Math.min(b[0], pl ? pl.lng : 180) - 0.4, Math.min(b[1], pl ? pl.lat : 90) - 0.4], [Math.max(b[2], pl ? pl.lng : -180) + 0.4, Math.max(b[3], pl ? pl.lat : -90) + 0.4]];
//             if (!zoomed.has(key)) {  // 흔들림 감지: 처음 잡혔을 때 흔들리는 관측점이 다 보이게 (긴급지진속보로 이미 옮겼으면 그대로)
//                 follow = { key, n: 0, at: Date.now() };
//                 const sameQuake = eewAt && ev.first && kmBetween(eewAt, ev.first) < 300;  // 같은 지진의 긴급지진속보로 방금 옮겼으면 그대로 (속보의 진앙이 더 정확하다)
//                 if (lastZoomKind === 'eew' && sameQuake && Date.now() - lastZoom < 90000) zoomed.set(key, Date.now());
//                 else { zoomTo('shake', key, text, () => map.fitBounds(box2, { padding: fitPad(), maxZoom: 7.5, duration: 1500, essential: true })); autoPin(specShake(ev)); }
//             } else if (follow && follow.key === key && follow.n < 4 && Date.now() - follow.at > 8000 && userAt < lastZoom) {
//                 // 흔들림이 퍼져 화면 밖으로 나가면 넓혀 따라간다 (8초에 한 번, 4번까지 · 그사이 지도를 직접 만졌으면 따라가지 않는다 · 좁히지는 않는다)
//                 const v = map.getBounds();
//                 if (b[0] < v.getWest() || b[1] < v.getSouth() || b[2] > v.getEast() || b[3] > v.getNorth()) {
//                     follow.n++; follow.at = Date.now(); lastZoom = Date.now();
//                     try { map.fitBounds(box2, { padding: fitPad(), maxZoom: map.getZoom(), duration: 1200, essential: true }); } catch (e) { /* 지도가 바뀌는 중 */ }
//                 }
//             }
//         }
//     }
//     const touched = () => { userAt = Date.now(); };
    function jmaZoom() {  // 기상청 새 지진 정보 (진원이 일본 둘레, 처음 본 것): 다른 자동 확대 뒤 5분이 지났으면 진앙으로
        if (!quakes.length) return;
        if (jmaSeen === null) { jmaSeen = new Set(quakes.map((q) => q.eid)); return; }  // 처음 받은 목록은 바탕 — 지난 지진으로는 옮기지 않는다
        quakes.forEach((q) => {
            if (q.lat == null || jmaSeen.has(q.eid)) return;
            jmaSeen.add(q.eid);
//             // 같은 지진으로 속보·흔들림 표지를 꽂아 둔 뒤면(300km 안, 15분 안) 지도는 그대로 두고 표지만 기상청 진앙으로 바꾼다
//             if (pin && (pin.kind === 'eew' || pin.kind === 'shake') && Date.now() - pin.at < 900000 && kmBetween(pin.getLngLat().toArray(), [q.lon, q.lat]) < 300) { autoPin(specQuake(q, 'jma'), q.eid); return; }
            if (!autoOn()) return;
            const inside = q.lon >= JAPAN[0] && q.lat >= JAPAN[1] && q.lon <= JAPAN[2] && q.lat <= JAPAN[3];
            if (!inside || !visible() || !mapShown() || Date.now() - lastZoom < JMA_AFTER_ZOOM_S * 1000) return;
            zoomTo('jma', 'jma:' + q.eid, `기상청 지진 정보 · ${q.anm || ''}${q.mag ? ' · M' + q.mag : ''} · 최대 진도 ${shindoText(q.maxi)}`,
                () => map.flyTo({ center: [q.lon, q.lat], zoom: zoomByMag(q.mag), offset: freeOffset(), duration: 1500, essential: true }));
            autoPin(specQuake(q, 'jma'), q.eid);
        });
    }
    // 창이 닫혀 있을 때 지도 위 작은 알림 (긴급지진속보 · 흔들림 감지 · 기상청 정보로 옮김)
    function renderToast() {
        let cls = '', html = '';
        if (mode === 'kr') {
            const k = kmaShow(), j = tsunami && tsunami.jma, east = j ? j.areas.filter((a) => a.lvl >= 2 && a.east) : [];
            if ((!k && !east.length) || !mapShown()) { hideToast(); return; }
            if (k) { cls = 'tsu' + (k.level >= 3 ? ' lv3' : k.level === 2 ? ' lv2' : ''); html = kmaHtml(k); }  // 한국 기상청 공식 발표가 맨 앞
            if (east.length) {
                if (!k) cls = 'tsu lv' + Math.max(...east.map((a) => a.lvl));
                html += (html ? '<div class="jq-sep"></div>' : '') + `<b>일본 ${h(east[0].kind)}</b> · 동해·대한해협 쪽 ${east.length}구역<br>${east.slice(0, 4).map((a) => `${tsuTag(a)} ${h(a.name)}`).join(' ')}${east.length > 4 ? ' …' : ''}`
                    + `<br><small>일본 기상청 발표 — 한국 해안은 ${k ? '위의 한국 기상청 발표가 기준' : '기상청 지진해일 특보를 확인'} · 1983·1993년엔 일본 쪽 발생 1시간 20분~1시간 40분 뒤 울릉도·동해안에 닿음</small>`;
            }
            return showToast(cls, html);
        }
        if (on || !watching || !mapShown()) { hideToast(); return; }
        const tj = tsunami && tsunami.jma && tsunami.jma.level >= 2 ? tsunami.jma : null, td = tsunami && tsunami.dart && tsunami.dart.length ? tsunami.dart : null;
//         if (eew) { cls = 'eew'; html = `<b>긴급지진속보 ${eew.alertflg === '警報' ? '(경보)' : '(예보)'}</b>${eew.is_training === 'true' ? ' · 훈련' : ''} · ${h(eew.region_name)} · M${h(eew.magunitude)} · 예상 최대 진도 <b>${h(shindoText(eew.calcintensity))}</b><br><small>지도의 파란 원 = P파, 붉은 원 = S파 (어림)</small>`; }
        if (tj) { cls = 'tsu lv' + tj.level; const w = tj.areas.filter((a) => a.lvl >= 2); html = `<b>${h(tj.areas[0].kind)}</b> · ${h(tsuCounts(w))}<br>${w.slice(0, 4).map((a) => `${tsuTag(a)} ${h(a.name)}`).join(' ')}${w.length > 4 ? ' …' : ''}<br><small>기상청 발표 · 지진 창에 도달 시각·관측</small>`; }
//         else if (eventFresh()) { const ev = shake.event; html = eventHtml(ev); }
        else if (td) { cls = 'tsu'; html = `<b>DART 부표 해수면 이상 감지</b> (NOAA)<br>${td.map((d) => `${h(d.id)} ${h(d.name)}`).join(' · ')}<br><small>부표가 스스로 이벤트 모드로 바뀜 — 공식 쓰나미 경보가 아님</small>`; }
        else if (lastZoomKind === 'jma' && Date.now() - lastZoom < 180000) { cls = 'jma'; html = `<b>${h(lastZoomText)}</b><br><small>새 지진 정보가 나와 지도를 옮겼습니다</small>`; }
        if (!html) { hideToast(); return; }
        showToast(cls, html);
    }
    function showToast(cls, html) {
        if (!toast) {
            toast = document.createElement('div'); toast.id = 'jq-toast';
            toast.innerHTML = '<div class="jq-tt"></div><div class="jq-tb"><button type="button" data-a="open">지진 창 열기</button><button type="button" data-a="hide">알림 닫기</button></div>';
            toast.onclick = (e) => { const a = e.target.dataset && e.target.dataset.a; if (a === 'open' && openWin) openWin(); if (a === 'hide') { toast.dataset.hid = String(Date.now()); toast.hidden = true; } };
            root.appendChild(toast);
            const tools = root.querySelector('.at-tools'); if (tools) toast.style.top = (tools.offsetTop + tools.offsetHeight + 6) + 'px';
        }
        if (toast.dataset.hid && Date.now() - Number(toast.dataset.hid) < 60000) return;  // 닫은 뒤 1분은 다시 띄우지 않는다
        toast.hidden = false; toast.className = cls; toast.querySelector('.jq-tt').innerHTML = html;
        const ob = toast.querySelector('[data-a="open"]'); if (ob) ob.hidden = mode === 'kr';  // 지진 창은 일본 탭에만
    }
    function hideToast() { if (toast) { toast.remove(); toast = null; } }

    // ---------------------------------------------------------------- 지도
    const OURS = ['jq-quakes'];
    function layers() {
        if (!map || !attached || !ready()) return;
        try {
            if (!map.getSource('jq-quakes')) map.addSource('jq-quakes', { type: 'geojson', data: EMPTY });
//             if (!map.getSource('jq-eew')) map.addSource('jq-eew', { type: 'geojson', data: EMPTY });
//             if (!map.getSource('jq-pts')) map.addSource('jq-pts', { type: 'geojson', data: EMPTY });
            if (!map.getLayer('jq-quakes')) map.addLayer({ id: 'jq-quakes', type: 'circle', source: 'jq-quakes', paint: {
                'circle-radius': ['interpolate', ['linear'], ['get', 'mag'], 0, 3, 3, 5, 5, 10, 7, 18, 9, 28], 'circle-color': ['get', 'color'],
                'circle-opacity': ['interpolate', ['linear'], ['get', 'hours'], 0, 0.9, 24, 0.6, 168, 0.3],
                'circle-stroke-color': ['case', ['<', ['get', 'hours'], 1], '#ffffff', '#000000'], 'circle-stroke-width': ['case', ['<', ['get', 'hours'], 1], 2, 0.7] } });
//             if (!map.getLayer('jq-eew-s')) map.addLayer({ id: 'jq-eew-s', type: 'fill', source: 'jq-eew', filter: ['==', ['get', 'kind'], 'S'], paint: { 'fill-color': '#ff3b30', 'fill-opacity': 0.1 } });
//             if (!map.getLayer('jq-eew-line')) map.addLayer({ id: 'jq-eew-line', type: 'line', source: 'jq-eew', filter: ['in', ['get', 'kind'], ['literal', ['P', 'S']]], paint: { 'line-color': ['match', ['get', 'kind'], 'P', '#4da3ff', '#ff3b30'], 'line-width': 2 } });
//             if (!map.getLayer('jq-eew-epi')) map.addLayer({ id: 'jq-eew-epi', type: 'circle', source: 'jq-eew', filter: ['==', ['get', 'kind'], 'epi'], paint: { 'circle-radius': 8, 'circle-color': 'rgba(0,0,0,0)', 'circle-stroke-color': '#ff3b30', 'circle-stroke-width': 3 } });
//             if (!map.getLayer('jq-pts')) map.addLayer({ id: 'jq-pts', type: 'circle', source: 'jq-pts', paint: {
//                 'circle-radius': 2.4, 'circle-color': ['get', 'color'], 'circle-stroke-color': '#000000', 'circle-stroke-width': 0.5 } });
//             // 관측점마다 진도 계급을 색 네모 + 숫자로 (2026-10-27 사용자: "색깔이나 동그라미가 아닌 색깔과 숫자로 더 직관적으로")
//             // 그림은 atlas.js 의 badgeImage 가 그린다('bdg|글자|색|w', w = 오르는 중 흰 테두리). 겹치면 센 곳부터, 가려진 곳은 위의 작은 점만
//             if (!map.getLayer('jq-pts-n')) map.addLayer({ id: 'jq-pts-n', type: 'symbol', source: 'jq-pts', filter: ['!=', ['get', 't'], '0'], layout: {  // 진도 0(오르기만 하는 곳)은 점만
//                 'icon-image': ['concat', 'bdg|', ['get', 't'], '|', ['get', 'color'], ['case', ['==', ['get', 'r'], 1], '|w', '']],
//                 'icon-size': ['interpolate', ['linear'], ['zoom'], 3, 0.75, 7, 1, 11, 1.2], 'icon-allow-overlap': false, 'icon-padding': 1, 'symbol-sort-key': ['-', 0, ['get', 'v']] } });
            lift();
        } catch (e) { /* 지도 꾸밈을 바꾸는 중이면 다음 styledata에 다시 */ }
    }
    // 우리 층은 늘 맨 위에, 보이게: 관제 화면이 바탕 지도를 다시 깔거나(그 아래로 밀림) 나라 탭에서 전세계 지도의 층을 숨길 때(지도가 늦게 뜨면 우리 층도 그 목록에 든다) 휩쓸리지 않게
    function lift() {
        OURS.forEach((id) => { if (map.getLayer(id) && map.getLayoutProperty(id, 'visibility') === 'none') map.setLayoutProperty(id, 'visibility', 'visible'); });
        const ids = map.getStyle().layers.map((l) => l.id);
        if (ids.slice(-OURS.length).join() !== OURS.join()) OURS.forEach((id) => { if (map.getLayer(id)) map.moveLayer(id); });
    }
    function paintAll() { paintQuakes(); }
//     function ring(lon, lat, km) {
//         const pts2 = [], k = Math.cos(lat * Math.PI / 180);
//         for (let i = 0; i <= 72; i++) { const a = i / 72 * 2 * Math.PI; pts2.push([lon + km / (111.32 * k) * Math.sin(a), lat + km / 111.32 * Math.cos(a)]); }
//         return pts2;
//     }
//     function paintEew() {
//         const src = map && map.getSource('jq-eew'); if (!src) return;
//         if (!eew || !now) { src.setData(EMPTY); return; }
//         const lat = parseFloat(eew.latitude), lon = parseFloat(eew.longitude), depth = parseFloat(eew.depth) || 10, sec = (jst(now) - jst(eew.origin_time)) / 1000;
//         if (!isFinite(lat) || !isFinite(lon)) { src.setData(EMPTY); return; }
//         const feats = [{ type: 'Feature', properties: { kind: 'epi' }, geometry: { type: 'Point', coordinates: [lon, lat] } }];
//         [['P', VP], ['S', VS]].forEach(([kind, v]) => { const r2 = (v * sec) ** 2 - depth ** 2; if (r2 > 0) feats.push({ type: 'Feature', properties: { kind }, geometry: { type: 'Polygon', coordinates: [ring(lon, lat, Math.sqrt(r2))] } }); });
//         src.setData({ type: 'FeatureCollection', features: feats });
//     }
//     // 관측점 점: 창이 열려 있으면 늘(진도 1 이상 + 오르는 곳), 닫혀 있으면 흔들림이 감지된 동안과 그친 뒤 SHAKE_SHOW_S초만
//     function paintPts() {
//         const src = map && map.getSource('jq-pts'); if (!src) return;
//         if (!shake || !pts || !(on || eventFresh())) { src.setData(EMPTY); return; }
//         const rising = new Set(shake.rising || []);
//         src.setData({ type: 'FeatureCollection', features: (shake.pts || []).filter(([i]) => pts[i]).sort((a, b) => a[1] - b[1]).map(([i, v]) => ({ type: 'Feature',
//             properties: { v, r: rising.has(i) ? 1 : 0, color: (SHINDO[rtClass(v)] || SHINDO[0])[1], t: (SHINDO[rtClass(v)] || SHINDO[0])[0] }, geometry: { type: 'Point', coordinates: [pts[i][5], pts[i][4]] } })) });  // 센 곳이 위에 그려지게
//     }

    // ---------------------------------------------------------------- 기상청 지진·쓰나미 (30초마다, 브라우저가 직접)
    async function jma() {
        try {
            const [list, tsu] = await Promise.all([fetch(`${JMA}quake/data/list.json?_=${Date.now()}`).then((r) => r.json()),
                fetch(API + 'tsunami', { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).catch(() => null)]);  // 쓰나미는 서버가 정리 (jp_tsunami.py)
            quakes = merge(list); if (tsu) tsunami = tsu; jmaAt = Date.now(); jmaErr = '';
            fetch(QAPI + 'kr_impact', { credentials: 'same-origin' }).then((r) => (r.ok ? r.json() : null)).then((d) => { if (d && Array.isArray(d.rows)) { krImpact = d.rows; if (openEid) renderList(); } }).catch(() => {});  // 한국 기상청 국외 지진 정보 (서버 60초 보관)
        } catch (e) { jmaErr = '기상청 지진 정보를 받지 못했습니다 (잠시 뒤 다시)'; }
        if (!attached) return;
        jmaZoom(); tsuZoom(); renderList(); renderTsunami(); paintQuakes(); renderToast();
        if (pin && (pin.kind === 'pick' || pin.kind === 'jma')) { const eid = pin.group.slice(pin.kind.length + 1), q = quakes.find((x) => x.eid === eid); if (q && q.lat != null) showPin(specQuake(q, pin.kind)); }  // 기상청이 진원·규모를 고쳐 발표하면 표지도 따라 고친다
    }
    function where(cod) {  // '+32.4+130.6-10000/' → [위도, 경도, 깊이 km]
        const m = /^([+-][\d.]+)([+-][\d.]+)(?:([+-]\d+))?\//.exec(cod || ''); if (!m) return null;
        return [parseFloat(m[1]), parseFloat(m[2]), m[3] ? Math.abs(parseInt(m[3], 10)) / 1000 : null];
    }
    function merge(list) {  // 같은 지진(eid)의 여러 발표를 하나로: 진원은 진원이 있는 마지막 발표, 진도는 진도가 있는 마지막 발표
        const by = new Map();
        (Array.isArray(list) ? list : []).slice().sort((a, b) => String(a.rdt).localeCompare(String(b.rdt))).forEach((x) => {
            if (!x.eid || x.ift === '取消') return;
            const q = by.get(x.eid) || { eid: x.eid };
            const at = where(x.cod);
            if (at) Object.assign(q, { lat: at[0], lon: at[1], depth: at[2], anm: x.anm, en: x.en_anm || '', mag: x.mag });
            if (x.maxi) q.maxi = x.maxi;
            if (Array.isArray(x.int) && x.int.length) q.int = x.int;
            q.at = q.at || x.at; q.ttl = x.ttl; q.rdt = x.rdt;
            if (!q.anm && x.anm) q.anm = x.anm;
            by.set(x.eid, q);
        });
        return [...by.values()].sort((a, b) => String(b.at).localeCompare(String(a.at)));
    }
    const hours = (at) => Math.max(0, (Date.now() - Date.parse(at)) / 3600000);
    const stamp = (at) => { const d = new Date(Date.parse(at)); return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`; };
    const badge = (maxi) => { const s = shindo(maxi); return s ? `<span class="jq-si" style="background:${s[1]}">${s[0]}</span>` : '<span class="jq-si" style="background:#333;color:#aaa">–</span>'; };
    function renderList() {
        const list = $q('#jq-list'), sub = $q('#jq-sub'); if (!list) return;
        const rows = quakes.slice(0, 40);
        sub.textContent = jmaErr || (jmaAt ? `기상청 지진 정보 ${rows.length}건 (최근 것부터) · ${new Date(jmaAt).toLocaleTimeString('ko-KR', { hourCycle: 'h23' })}에 받음 · 누르면 그곳으로` : '기상청 지진 정보를 불러오는 중...');
        list.innerHTML = rows.map((q) => `<div class="jq-row${openEid === q.eid ? ' sel' : ''}" data-eid="${h(q.eid)}"><span class="t">${h(stamp(q.at))}</span>${badge(q.maxi)}<span class="w">${q.mag ? 'M' + h(q.mag) + ' · ' : ''}${h(q.anm || '진원 조사 중')}${q.depth != null ? ` · 깊이 ${Math.round(q.depth)}km` : ''}${q.en ? `<small>${h(q.en)}</small>` : ''}</span></div>`
            + (openEid === q.eid ? `<div class="jq-more">${detail(q)}</div>` : '')).join('') || (jmaAt ? '<div class="jq-sub">지진 정보가 없습니다</div>' : '');
    }
    function detail(q) {
        const prefs = (q.int || []).slice().sort((a, b) => RANK.indexOf(b.maxi) - RANK.indexOf(a.maxi)).map((p) => `${h(PREF[+p.code] || p.code)} ${h(shindoText(p.maxi))}`);
        // 한국 기상청 국외 지진 정보 가운데 같은 지진(발생 5분 안 · 진앙 300km 안)이 있으면 국내 영향을 같이 (2026-10-27)
        const t = Date.parse(q.at) / 1000, k = q.lat == null ? null : krImpact.filter((r) => r.ts && Math.abs(r.ts - t) <= 300 && kmBetween([r.lon, r.lat], [q.lon, q.lat]) <= 300).sort((a, b) => Math.abs(a.ts - t) - Math.abs(b.ts - t))[0];
        const kr = k ? `<br>한국 기상청: 규모 ${h(k.mag)}${k.int ? ` · 국내 ${/진도/.test(k.int) ? '' : '진도 '}${h(k.int)}` : ''}${k.rem ? ` · ${h(k.rem)}` : ''}` : '';
        return `${h(TITLE[q.ttl] || q.ttl || '')}${q.at ? ' · 발생 ' + h(stamp(q.at)) : ''}<br>${prefs.length ? '지역별 최대 진도: ' + prefs.join(' · ') : '진도 정보 없음'}${kr}`;
    }
    // 쓰나미 칸: 기상청 발령(센 구역부터 · 색 네모 = 예상 최대 높이) · 해안 관측 · 먼바다 관측 · 먼바다 관측으로 어림한 해안 높이 · DART 부표 이상 감지
    const hm = (s) => (s ? new Date(s * 1000).toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }) : '');
    const tsuTag = (a) => `<span class="jq-si" style="background:${a.color};color:${a.lvl >= 3 ? '#fff' : '#000'}">${h(a.height || '–')}</span>`;
    function tsuCounts(areas) {
        const n = {}; areas.forEach((a) => { const k = a.kind.split(' (')[0]; n[k] = (n[k] || 0) + 1; });
        return Object.entries(n).map(([k, v]) => `${k} ${v}`).join(' · ') + '구역';
    }
    function renderTsunami() {
        const b = $q('#jq-tsu'); if (!b) return;
        const j = tsunami && tsunami.jma, dart = (tsunami && tsunami.dart) || [], areas = (j && j.areas) || [];
        const obs = (j && j.obs) || [], off = (j && j.offshore) || [], est = (j && j.estimate) || [];
        if (!areas.length && !dart.length && !obs.length && !off.length) { b.hidden = true; return; }
        b.hidden = false; b.className = 'jq-tsu lv' + ((j && j.level) || 0);
        const ev = j && j.events && j.events[0], warn = areas.filter((a) => a.lvl >= 2), fc = areas.filter((a) => a.lvl < 2);
        let html = '';
        if (areas.length) {
            html += `<b>${h(areas[0].kind)}</b>${ev ? ` · ${h(ev.anm)}${ev.mag ? ' M' + h(ev.mag) : ''} · ${h(hm(ev.rdt))} 발표` : ''}<br><small>${h(tsuCounts(areas))} · 색 네모 = 예상 최대 높이</small>`;
            html += warn.slice(0, 14).map((a) => `<div class="jq-ta">${tsuTag(a)} ${h(a.name)}${a.arrival ? ` · 1파 ${h(hm(a.arrival))}` : a.cond ? ` · ${h(a.cond)}` : ''}</div>`).join('');
            if (warn.length > 14) html += `<div class="jq-ta"><small>그 밖의 경보·주의보 ${warn.length - 14}구역 — 지도의 해안선 색</small></div>`;
            if (fc.length) html += `<div class="jq-ta"><small>예보(해수면 변동): ${h(fc.slice(0, 8).map((a) => a.name).join(' · '))}${fc.length > 8 ? ` 외 ${fc.length - 8}` : ''}</small></div>`;
        }
        const ob = (o) => `<div class="jq-ta"><b>${h(o.height || o.cond || '–')}</b> · ${h(o.name)}${o.sensor ? ` (${h(o.sensor)})` : ''}${o.max_at ? ` · ${h(hm(o.max_at))}` : ''}${o.init ? ` · ${h(o.init)}` : ''}${o.cond && o.height ? ` · ${h(o.cond)}` : ''}</div>`;
        if (obs.length) html += `<div class="jq-th">해안 관측 (최대 높이)</div>` + obs.slice(0, 8).map(ob).join('');
        if (off.length) html += `<div class="jq-th">먼바다 관측 (GPS 파랑계·해저 수압계)</div>` + off.slice(0, 6).map(ob).join('');
        if (est.length) html += `<div class="jq-th">먼바다 관측으로 어림한 해안 높이</div>` + est.slice(0, 6).map((e) => `<div class="jq-ta"><b>${h(e.height || '–')}</b> · ${h(e.name)}${e.arrival ? ` · ${h(hm(e.arrival))}` : e.fcond ? ` · ${h(e.fcond)}` : ''}</div>`).join('');
        if (dart.length) html += `<div class="jq-th">DART 부표 해수면 이상 감지 (NOAA · 부표 스스로 판단)</div>` + dart.map((d) => `<div class="jq-ta">${h(d.id)} ${h(d.name)}${d.since ? ` · ${h(hm(d.since))}부터` : ''}${d.dev != null ? ` · 편차 ${h(d.dev)}cm (어림)` : ''}</div>`).join('');
        html += `<div class="jq-ta"><small>기상청(気象庁) 발표 · DART = 미국 해양대기청(NOAA)</small></div>`;
        b.innerHTML = html;
    }
    // 쓰나미 경보·주의보가 새로 나오면(구역이 늘거나 같은 구역이 더 센 종류로 바뀌면) 그 해안 전체가 보이게. 처음 받은 상태는 바탕 — 이미 발령 중인 것으로는 옮기지 않는다
    function tsuZoom() {
        const j = tsunami && tsunami.jma; if (!j) return;
        const keys = new Set((j.key || '').split('|').filter(Boolean));
        if (tsuSeen === null) { tsuSeen = keys; return; }
        const fresh = [...keys].filter((k) => !tsuSeen.has(k)); tsuSeen = keys;
        if (!fresh.length || !j.bbox || !autoOn() || !visible() || !mapShown()) return;
        const warn = j.areas.filter((a) => a.lvl >= 2);
        zoomTo('tsunami', 'tsu:' + j.key, `${j.areas[0].kind} · ${warn.length}구역`, () => map.fitBounds([[j.bbox[0], j.bbox[1]], [j.bbox[2], j.bbox[3]]], { padding: fitPad(), maxZoom: 7, duration: 1500, essential: true }));
    }
    function paintQuakes() {
        const src = map && map.getSource('jq-quakes'); if (!src) return;
        if (!on) { src.setData(EMPTY); return; }  // 7일 진앙 동그라미는 창이 열려 있을 때만
        src.setData({ type: 'FeatureCollection', features: quakes.filter((q) => q.lat != null && hours(q.at) < 168).map((q) => ({ type: 'Feature',
            properties: { eid: q.eid, mag: parseFloat(q.mag) || 0, hours: hours(q.at), color: (shindo(q.maxi) || [0, '#7d7d7d'])[1] }, geometry: { type: 'Point', coordinates: [q.lon, q.lat] } })).reverse() });  // 새것이 위에 그려지게
    }
    // 목록이나 지도 동그라미를 누르면: 그 줄을 펴고, 진앙에 표지를 꽂고, (목록에서 눌렀으면) 지진 창에 가리지 않는 곳으로 지도를 옮긴다.
    // 같은 줄을 다시 누르면 접고 표지를 뗀다.
    function pickQuake(eid, fly) {
        const q = quakes.find((x) => x.eid === eid); if (!q || !on) return;
        openEid = openEid === eid && fly ? '' : eid;
        if (folded) $q('#jq-fold').click();
        renderList();
        const row = $q(`[data-eid="${CSS.escape(eid)}"]`); if (row && !fly) row.scrollIntoView({ block: 'nearest' });
        if (!openEid) { hidePin(); return; }
        showPin(specQuake(q, 'pick'));
        if (fly && q.lat != null) map.flyTo({ center: [q.lon, q.lat], zoom: Math.max(map.getZoom(), 7), offset: freeOffset(), duration: 800 });
    }
    // 진앙 표지 (2026-10-26 사용자: 목록을 눌러도 지도가 옮겨 가기만 하고 정확히 어느 지점인지 안 보임 → "자동확대될때도 당연히 볼수있어야지")
    // 가운데 점·십자선·퍼지는 고리 + 위에 카드. 7일치 동그라미가 겹쳐 있어도 그 지진이 어디인지 바로 보이게. 한 번에 하나만.
    //  · pick  목록·지도 동그라미를 누름 (노랑) — 창을 닫거나, 카드의 ×, 같은 줄을 다시 누르면 뗀다
    //  · jma   기상청 새 지진 정보로 자동 확대 (노랑) · eew 긴급지진속보로 자동 확대 (빨강, 속보가 갱신되면 따라 바뀜)
    //  · shake 흔들림 감지로 자동 확대 (주황) — 진앙을 모르므로 가장 세게 흔들린 관측점에 꽂고 '진앙 아님'이라고 적는다
    //  자동 확대로 꽂은 표지는 카드의 ×, 다른 표지, 일본 탭을 떠날 때 뗀다. 같은 지진(300km 안, 15분 안)의 기상청 정보가 나오면 그 진앙으로 바꾼다.
    const deg = (lat, lon) => `${lat >= 0 ? `북위 ${lat.toFixed(2)}°` : `남위 ${(-lat).toFixed(2)}°`} · ${lon >= 0 ? `동경 ${lon.toFixed(2)}°` : `서경 ${(-lon).toFixed(2)}°`}`;
    function specQuake(q, kind) {
        const sh = shindo(q.maxi);
        return { kind, group: kind + ':' + q.eid, key: [kind, q.eid, q.lat, q.lon, q.mag, q.maxi, q.depth, q.anm, q.at].join('|'), lon: q.lon, lat: q.lat,
            tag: kind === 'jma' ? '기상청 새 지진 정보' : '', name: `${q.mag ? 'M' + h(q.mag) + ' · ' : ''}${h(q.anm || '진원 조사 중')}`, en: q.en ? h(q.en) : '',
            line: `${badge(q.maxi)} 최대 진도${q.depth != null ? ` · 깊이 ${Math.round(q.depth)}km` : ''}${q.at ? ' · ' + h(stamp(q.at)) : ''}`,
            short: `${sh ? '진도 ' + h(sh[0]) : '진도 –'}${q.depth != null ? ` · 깊이 ${Math.round(q.depth)}km` : ''}`, where: '진앙' };
    }
//     function specEew(e) {
//         return { kind: 'eew', group: 'eew:' + e.report_id, key: ['eew', e.report_id, e.report_num, e.latitude, e.longitude, e.magunitude, e.calcintensity, e.alertflg, e.depth].join('|'),
//             lon: parseFloat(e.longitude), lat: parseFloat(e.latitude),
//             tag: `긴급지진속보 ${e.alertflg === '警報' ? '(경보)' : '(예보)'} 제${h(e.report_num)}보${e.is_final === 'true' ? ' · 최종' : ''}${e.is_training === 'true' ? ' · 훈련' : ''}`,
//             name: `M${h(e.magunitude)} · ${h(e.region_name)}`, en: '', line: `${badge(e.calcintensity)} 예상 최대 진도 · 깊이 ${h(e.depth)} · 발생 ${hhmmss(e.origin_time)}`,
//             short: `속보 · 예상 진도 ${h(shindoText(e.calcintensity))}`, where: '진앙(속보)' };
//     }
//     function specShake(ev) {
//         const top = ev && ev.top && ev.top[0], p = top && pts && pts[top[0]]; if (!p) return null;
//         return { kind: 'shake', group: 'shake:' + ev.id, key: ['shake', ev.id, top[0], ev.level.toFixed(1), ev.n, ev.active].join('|'), lon: p[5], lat: p[4],
//             tag: `흔들림 감지 ${ev.active ? '· 흔들리는 중' : '· 그침'} — 진앙 아님`, name: `가장 센 곳 · ${h(place(top[0]))}`, en: '',
//             line: `${rtBadge(ev.level)} 최대 실시간 진도 ${ev.level.toFixed(1)} · 관측점 ${ev.n}곳`, short: `진앙 아님 · 실시간 진도 ${ev.level.toFixed(1)}`, where: '관측점(어림)' };
//     }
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
