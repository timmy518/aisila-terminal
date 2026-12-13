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
