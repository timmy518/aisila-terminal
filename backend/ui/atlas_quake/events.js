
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
