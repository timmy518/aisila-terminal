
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
