
    // ---------------------------------------------------------------- 설정 창
    let setCapture = null;
    function toggleSettings(open, section) {
        $('set-overlay').hidden = !open; setCapture = null;
        if (!open) return;
        renderSettings(); tossLoad(); optKeysLoad();
        if (section && $('set-' + section)) $('set-' + section).scrollIntoView();
    }
    function renderSettings() {
        const on = (v) => `class="chip${v ? ' on' : ''}"`, words = watchWords(), hits = watch.hits, tossKeep = tossInputs(), optKeep = optInputs();
        const keyRows = PAGES.map((p) => ['tab:' + p.id, `${p.group ? GROUPS[p.group] + ' › ' : ''}${p.label} 탭`]).concat(SET_KEYS.map((k) => [k[0], k[1]]));
        $('set-box').innerHTML = `<div class="set-sec"><h3>계정</h3><div class="set-row"><a class="chip" href="/account" style="text-decoration:none">계정 관리 (아이디·비밀번호 바꾸기 · 메일 설정)</a> <button type="button" class="chip" onclick="fetch('/auth/logout', { method: 'POST' }).then(() => { location.href = '/login'; })">로그아웃</button></div></div>${tossSection()}${optKeysSection()}<div class="set-sec" id="set-news"><h3>뉴스</h3>
            <div class="set-row"><label>비슷한 제목 묶기 <small>같은 소식을 여러 매체가 쓰면 한 줄로 접고 "외 n곳"으로 펼칩니다 — 언어가 달라도 번역된 제목이 비슷하면 묶습니다 (시장 탭·뉴스 탭의 뉴스 목록)</small></label><button type="button" ${on(SET.group)} data-set="group">${SET.group ? '켜짐' : '꺼짐'}</button></div>
            <div class="set-row"><label>자료 기준 시각 표시 <small>칸 제목 옆에 서버가 자료를 만든 시각을 적습니다 (뉴스, 주요 시장, 매크로)</small></label><button type="button" ${on(SET.asOf)} data-set="asOf">${SET.asOf ? '켜짐' : '꺼짐'}</button></div></div>`
            + `<div class="set-sec" id="set-watch"><h3>낱말 감시</h3>
            <div class="set-row"><label>감시 켜기 <small>등록한 낱말이 든 새 기사가 들어오면 오른쪽 아래에 띄우고 위쪽 "감시" 단추에 최근 1시간 건수를 적습니다. 어느 탭을 보고 있어도 1분마다 살핍니다 (이 탭이 열려 있는 동안만)</small></label><button type="button" ${on(SET.watchOn)} data-set="watchOn">${SET.watchOn ? '켜짐' : '꺼짐'}</button></div>
            <div class="set-row"><label>소리 <small>걸리면 짧게 울립니다 (브라우저 정책상 이 화면을 한 번 누른 뒤부터 납니다)</small></label><button type="button" ${on(SET.watchSound)} data-set="watchSound">${SET.watchSound ? '켜짐' : '꺼짐'}</button></div>
            <div class="set-row" style="align-items:flex-start"><label>낱말 <small>쉼표나 줄바꿈으로 나눕니다. 제목(번역된 제목 포함)과 매체 이름에서 찾고 대소문자는 가리지 않습니다. 예: 삼성전자, 금리 인하, nvidia</small></label><textarea id="set-words" rows="4" style="width:46%">${esc(SET.watchWords)}</textarea></div>
            <div class="set-row"><label>걸린 기사 ${hits.length}건${words.length ? ` · 감시 낱말 ${words.length}개` : ' · 낱말이 없습니다'}</label><button type="button" class="chip" data-a="watch-clear">목록 지우기</button></div>
            <div class="set-hits">${hits.slice(0, 60).map((h) => `<a class="news-row" href="${esc(h.link)}" target="_blank" rel="noopener noreferrer"><span class="ago">${ago(h.ts)}</span><span class="src">${esc(h.word)}</span><span class="ttl" title="${esc(h.title)}">${esc(h.title)} <small style="color:var(--text-dim)">· ${esc(h.src)}</small></span></a>`).join('') || '<div class="empty">아직 걸린 기사가 없습니다</div>'}</div></div>`
            + `<div class="set-sec" id="set-keys"><h3>단축키 <small>칸을 누르고 키를 누르면 바뀝니다 · Esc 취소 · Backspace 지움(끄기) · 글 입력 중에는 듣지 않습니다</small></h3>
            ${keyRows.map(([id, label]) => `<div class="set-row"><label>${esc(label)}</label><button type="button" class="chip set-key${setCapture === id ? ' on' : ''}" data-key="${id}">${setCapture === id ? '키를 누르세요' : esc(keyOf(id) || '없음')}</button></div>`).join('')}
            <div class="set-row"><label></label><button type="button" class="chip" data-a="keys-reset">기본값으로</button></div></div>`
            + `<div class="set-sec"><h3>창</h3><div class="set-row"><label>지금 보는 탭을 새 창으로 <small>다른 모니터에 두고 볼 때. 위쪽 "새 창" 단추, 또는 탭 단추를 Ctrl 누른 채 눌러도 됩니다</small></label><button type="button" class="chip" data-a="pop">새 창 열기</button></div>
            <div class="set-note">이 설정은 이 브라우저에만 저장됩니다. 서버 쪽 설정(열쇠 등)은 서버의 data/settings.json에 있습니다.</div></div>`;
        tossRestore(tossKeep); optRestore(optKeep);
    }
