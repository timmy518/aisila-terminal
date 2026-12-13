    function open(opts) {
        map = opts.map; root = opts.root; onClose = opts.close; if (opts.ready) ready = opts.ready; if (opts.auto) autoOn = opts.auto;
        if (on && box) return;
        on = true; style();
        box = document.createElement('div'); box.id = 'jq-box';
        box.innerHTML = `<div class="jq-head"><b>일본 지진·쓰나미</b><button type="button" id="jq-fold" title="창을 접고 펴기">접기</button><button type="button" id="jq-x" title="닫기 (일본 탭에 있는 동안은 자동 확대를 위해 지켜보기는 이어진다)">닫기</button></div>`
            + `<div class="jq-body"><div class="jq-tsu" id="jq-tsu" hidden></div>`
//             + `<div class="jq-mon" title="강진 모니터: 전국 관측점의 지금 흔들림(진도 환산). 1초마다 바뀐다"><img alt="" src="${API}static/base"><img alt="" id="jq-est" hidden><img alt="" id="jq-rt"><img alt="" id="jq-ps" hidden></div>`
//             + `<div class="jq-scale"><img alt="진도 눈금" src="${API}static/scale"><span><span id="jq-clock"></span> <span id="jq-lag"></span></span></div><div class="jq-now" id="jq-now"></div><div class="jq-msg" id="jq-msg"></div>`
            + `<div class="jq-sub" id="jq-sub">기상청 지진 정보를 불러오는 중...</div><div id="jq-list"></div>`
            + `<div class="jq-src">일본 기상청(気象庁) 지진·쓰나미 발표를 한국어로 옮겨 지도에 표시합니다. 강진 모니터와 긴급지진속보는 제공하지 않습니다.</div></div>`;
        root.appendChild(box);
        const tools = root.querySelector('.at-tools'); if (tools) box.style.top = (tools.offsetTop + tools.offsetHeight + 6) + 'px';
        $q('#jq-x').onclick = () => (onClose ? onClose() : close());
        $q('#jq-fold').onclick = () => { folded = !folded; box.classList.toggle('folded', folded); $q('#jq-fold').textContent = folded ? '펴기' : '접기'; };
        $q('#jq-list').onclick = (e) => { const row = e.target.closest('[data-eid]'); if (row) pickQuake(row.dataset.eid, true); };
        hideToast();
        attach();
        renderList(); renderTsunami(); paintQuakes();
        jma();
    }
    function close() {
        on = false; openEid = ''; if (pin && pin.kind === 'pick') hidePin();  // 자동 확대로 꽂은 표지는 창을 닫아도 남긴다
        if (box) box.remove();
        box = null;
        if (!watching) detach(); else { paintQuakes(); renderToast(); }
    }
