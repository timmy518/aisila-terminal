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
