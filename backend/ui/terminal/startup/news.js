    $('news-filters').innerHTML = '<span id="news-cat"></span><span class="sep"><span class="sub" id="news-ko-note"></span><button type="button" class="chip" id="news-tr">번역</button><button type="button" class="chip" id="news-orig" title="영어 제목을 번역하지 않고 원문 그대로 봅니다 (번역된 제목에 마우스를 올려도 원문이 나옵니다)">원문</button><span id="news-lang"></span></span>';
    $('news-orig').onclick = $('nw-orig').onclick = $('nw-soc-orig').onclick = () => { newsOrig = !newsOrig; store.set('newsOrig', newsOrig ? '1' : '0'); renderNews(); renderAllNews(); renderSocial(); };  // 시장 탭과 뉴스 탭이 같이 쓴다
    $('news-tr').onclick = requestTranslation;
    chips('brk-side', [['all', '전체'], ['ko', '국내'], ['en', '해외']], brkSide, (v) => { brkSide = v; store.set('brkSide', v); brkTop = ''; renderNews(); });
    $('breaking').addEventListener('mouseenter', () => { brkHover = true; });
    $('breaking').addEventListener('mouseleave', () => { brkHover = false; });
    // 속보가 칸에 다 안 들어가면 4초마다 한 줄씩 넘기고, 끝에 닿으면 처음으로 돌아간다. 마우스를 올리면 멈춘다
    setInterval(() => {
        const box = $('breaking'), row = box.querySelector('.brk-row');
        if (brkHover || document.hidden || !onPage('market') || !row || box.scrollHeight <= box.clientHeight + 2) return;
        if (box.scrollTop + box.clientHeight >= box.scrollHeight - 2) box.scrollTo({ top: 0, behavior: 'smooth' });
        else box.scrollBy({ top: row.offsetHeight, behavior: 'smooth' });
    }, 4000);
    multiChips('news-cat', [['all', '전체'], ['market', '증시·경제'], ['crypto', '크립토'], ['war', '전쟁·외교'], ['politics', '정치'], ['general', '일반']], newsCat, (v) => { newsCat = v; renderNews(); });
    chips('news-lang', [['all', '전체'], ['ko', '국내'], ['en', '해외']], newsLang, (v) => { newsLang = v; store.set('newsLang', v); renderNews(); });
    // 뉴스 탭
    const nwSide = [['all', '전체'], ['ko', '국내'], ['en', '해외']];
    multiChips('nw-cat', NW_CATS, nwCat, (v) => { nwCat = v; store.set('nwCat', v); nwShow = 600; renderAllNews(); $('nw-list').scrollTop = 0; });
    chips('nw-lang', nwSide, nwLang, (v) => { nwLang = v; store.set('nwLang', v); nwShow = 600; renderAllNews(); $('nw-list').scrollTop = 0; });
    $('nw-list').addEventListener('click', (ev) => {
        if (ev.target.id === 'nw-more') { nwShow += 600; renderAllNews(); }
        else if (ev.target.id === 'nw-full') { nwFull = true; nwFullAt = 0; ev.target.textContent = '받는 중...'; loadAllNews().catch((err) => console.warn(err)); }
    });
    multiChips('nw-brk-cat', NW_CATS, nwBrkCat, (v) => { nwBrkCat = v; store.set('nwBrkCat', v); renderAllNews(); $('nw-brk').scrollTop = 0; });
    chips('nw-brk-lang', nwSide, nwBrkLang, (v) => { nwBrkLang = v; store.set('nwBrkLang', v); renderAllNews(); $('nw-brk').scrollTop = 0; });
    chips('nw-hours', [['3', '3시간'], ['12', '12시간'], ['24', '24시간']], nwHours, (v) => { nwHours = v; store.set('nwHours', v); renderAllNews(); });
    $('nw-q').addEventListener('input', () => { nwQuery = $('nw-q').value; nwShow = 600; renderAllNews(); $('nw-list').scrollTop = 0; });
