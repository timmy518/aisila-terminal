
    // ---------------------------------------------------------------- 뉴스

    let news = [], newsCat = 'all', newsLang = store.get('newsLang', 'all');

    function ago(ts) {
        const min = Math.max(0, Math.floor((Date.now() / 1000 - ts) / 60));
        return min < 1 ? '방금' : min < 60 ? `${min}분 전` : min < 1440 ? `${Math.floor(min / 60)}시간 전` : `${Math.floor(min / 1440)}일 전`;
    }

    // ---- 제목 번역: 서버가 번역해 준 제목(ko)을 보여준다. 번역 엔진(Gemini, 막히면 구글 Apps Script)은 서버의 data/settings.json에서 켠다
    let newsOrig = store.get('newsOrig', '0') === '1', trBusy = false, trMsg = '';
    const BRK_HOURS = 3, BRK_MIN = 5;  // 속보 테이프에 두는 시간, 속보가 뜸할 때 국내·해외 각각 채워 두는 최소 건수
    let brkSide = store.get('brkSide', 'all'), brkTop = '', brkHover = false;
