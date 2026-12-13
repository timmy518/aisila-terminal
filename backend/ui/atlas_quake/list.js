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
