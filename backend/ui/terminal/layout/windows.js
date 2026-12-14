
    // 랩(통계 분석 도구)과 관제(실시간 지도)는 처음 열 때 화면 파일을 불러온다. 파일은 서버가 요청마다 읽으므로 고치면 바로 반영된다
    var tabState = {}, tabLoaded = {};
    function openTab(id, name, base, files, start) {
        if (tabState[id]) return tabState[id] === 'ready';
        tabState[id] = 'loading';
        const root = $('page-' + id);
        root.innerHTML = `<div class="empty">${name}을(를) 불러오는 중...</div>`;
        const load = (file) => new Promise((done, fail) => {
            const node = document.createElement(file.endsWith('.css') ? 'link' : 'script');
            if (node.tagName === 'LINK') { node.rel = 'stylesheet'; node.href = base + file; } else node.src = base + file;
            node.onload = done; node.onerror = fail;
            document.head.appendChild(node);
        });
        tabLoaded[id] = files.reduce((chain, file) => chain.then(() => load(file)), Promise.resolve()).then(() => { start(root); tabState[id] = 'ready'; })
            .catch(() => { tabState[id] = ''; root.innerHTML = `<div class="empty">${name} 파일을 불러오지 못했습니다. 서버(컨테이너)를 다시 켠 뒤 이 탭을 다시 열어 주세요.</div>`; });
        return false;
    }
    function labOpen() { return openTab('lab', '랩', '/api/mkt/lab/file/', ['lab.css', 'lab_formula.js', 'lab_formula2.js', 'lab_chart.js', 'lab.js'], (root) => Lab.start(root)); }  // lab_formula2: 검정·시계열·성과·기술지표·채권 (2026-10-11)
    function atlasOpen() { if (openTab('atlas', '관제', '/api/mkt/atlas/file/', ['atlas.css', 'atlas.js'], (root) => Atlas.start(root))) Atlas.shown(); }
