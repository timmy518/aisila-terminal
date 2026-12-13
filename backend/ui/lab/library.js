
    // ---------------------------------------------------------------- 오른쪽: 내 공식, 저장
    function renderMine(box) {
        box.innerHTML = `<div class="lab-form"><div class="desc">직접 만든 공식. <b>이름(입력1, 입력2) = 식</b> 꼴로 쓰면 공식 목록의 "내 공식"에 들어가고, 다른 식 안에서도 부를 수 있습니다.<br>예: <b>증감상관(a, b) = 상관(차분(a), 차분(b))</b></div>`
            + `<textarea id="lab-def" spellcheck="false" placeholder="내지표(x, n) = 이동평균(x, n) / 이동표준편차(x, n)"></textarea><div class="row"><label></label><button type="button" class="act" data-a="def">저장</button></div><div class="msg" id="lab-def-msg"></div></div>`
            + (ws.fns.map((text, i) => `<div class="lab-item"><div class="top"><span class="name" title="${esc(text)}">${esc(text)}</span><button type="button" class="x" data-a="undef" data-i="${i}" title="지우기">✕</button></div></div>`).join('') || '<div class="empty">아직 만든 공식이 없습니다</div>');
    }
    function renderSave(box) {
        const list = saved();
        box.innerHTML = `<div class="lab-form"><div class="desc">지금 작업판(자료·공식·차트 구성·구간 대조·내 공식)을 이름 붙여 저장합니다. 이 브라우저에 저장되며, 다른 기기로 옮기려면 파일로 내보내세요.</div>`
            + `<div class="row"><label>이름</label><input type="text" id="lab-save-name" placeholder="예: 금리 대조"><button type="button" class="act" data-a="save">저장</button></div><div class="row wrap"><button type="button" class="chip" data-a="export">파일로 내보내기</button><button type="button" class="chip" data-a="import">파일 가져오기</button><button type="button" class="chip" data-a="clear" title="지금 작업판을 비운다 (저장해 둔 것은 그대로)">새 작업판</button></div><div class="msg" id="lab-save-msg"></div></div>`
            + (Object.keys(list).map((name) => `<div class="lab-item"><div class="top"><span class="name">${esc(name)}</span><small style="color:var(--text-dim)">자료·공식 ${list[name].items.length}개</small><button type="button" class="chip" data-a="load" data-name="${esc(name)}">불러오기</button><button type="button" class="x" data-a="drop" data-name="${esc(name)}" title="지우기">✕</button></div></div>`).join('') || '<div class="empty">저장한 작업판이 없습니다</div>');
    }
