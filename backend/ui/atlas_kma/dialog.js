    function open(root, close, usage) {
        onClose = close; onUse = usage;
        if (box === root && items) return;  // 이미 차려 둔 화면: 보던 그대로
        box = root;
        box.innerHTML = `<div class="ak-bar"><b>기상청 자료실</b><span class="dim" id="ak-count"></span><span class="use"></span><button type="button" class="chip" data-a="close">닫기</button></div>`
            + `<div class="ak-body"><div class="ak-left"><div class="ak-find"><select id="ak-cat"></select><input type="text" id="ak-q" placeholder="이름·주소로 찾기 (예: 레이더, buoy, 태풍)" autocomplete="off"></div><div class="ak-list" id="ak-list"><div class="empty">목록을 받는 중...</div></div></div>`
            + `<div class="ak-right" id="ak-right"><div class="empty">왼쪽에서 API를 고르면 인자와 설명이 나옵니다.<br><br>'부르기'를 누르면 서버가 기상청 API허브를 한 번 부릅니다 (하루 한도에서 1건). 같은 인자로 2분 안에 다시 누르면 받아 둔 것을 보여 줍니다.<br><br>지도의 기상청 레이어(기온·바람·해수온·낙뢰 …)는 여기와 따로, 왼쪽 레이어 목록에서 켭니다.</div></div></div>`;
        box.onclick = click;
        $('#ak-cat').onchange = (ev) => { pick.cat = ev.target.value; list(); };
        $('#ak-q').oninput = (ev) => { pick.q = ev.target.value.trim().toLowerCase(); list(); };
        getJSON(API + 'catalog').then((body) => {
            items = body.items.map(([id, cat, sub, group, name, kind, tail]) => ({ id, cat, sub, group, name, kind, tail, hay: `${cat} ${sub} ${group} ${name} ${tail}`.toLowerCase() }));
            const cats = [...new Set(items.map((i) => i.cat))];
            $('#ak-cat').innerHTML = `<option value="">전체 분류 (${items.length})</option>` + cats.map((c) => `<option value="${esc(c)}">${esc(c)} (${items.filter((i) => i.cat === c).length})</option>`).join('');
            use(body.usage); list();
        }).catch(() => { $('#ak-list').innerHTML = '<div class="empty">목록을 받지 못했습니다. 서버(컨테이너)를 다시 켠 뒤에 쓸 수 있습니다.</div>'; });
    }

