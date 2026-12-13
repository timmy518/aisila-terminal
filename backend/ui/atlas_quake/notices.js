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
