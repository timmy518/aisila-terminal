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
