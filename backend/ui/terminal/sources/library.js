function libraryResults() {
    const cards = selectCards(data.cards, index, filters, favorites).filter(c=>
        (!filters.region||scopeOf(c)===filters.region)&&(!filters.access||accessOf(c).includes(filters.access)));
    const nav = pager(cards.length);
    const content = cards.slice((page - 1)*size, page*size).map(c =>
        `<article class="os-card"><div class="os-row"><span class="os-kicker">${c.id} / ${esc(c.screen)}</span>${flag(c.grade)}</div>
        ${button(c.name, 'card', c.id, 'os-link')}
        <small>${esc(scopeOf(c))} · ${esc(c.cat)} · ${esc(c.theme)}${c.price ? ' · '+esc(c.price) : ''}</small>
        <p>${esc(c.a)}</p><p class="os-sub">${esc(c.b)}</p>
        <div class="os-actions">${button('상세','card',c.id)}${forCard(c).length?button('조회 옵션','reader',forCard(c)[0].name):''}${favButton(c.id)}${extras.map(fn => fn(c)).join('')}</div></article>`
    ).join('');
    $('os-results').innerHTML = nav + (content ? `<div class="os-grid">${content}</div>`
        : `<div class="os-box">일치하는 출처가 없습니다. ${button('필터 초기화','clear')}</div>`) + (cards.length>size ? nav : '');
}
let filtersOpen=false;
function library() {
    const list = data.cards;
    const options = k => [k,...unique(list.map(c => c[k]))];
    main.innerHTML = `<div class="os-box">
        <div class="os-toolbar">
            <label class="os-query">출처와 용도 검색<input type="search" value="${esc(filters.q)}" maxlength="160" autocomplete="off" id="os-query" placeholder="예) 산불, 관보, NASA FIRMS"></label>
            <button type="button" id="os-filter-toggle" aria-controls="os-facets" aria-expanded="${filtersOpen}">
                상세 필터 ${Object.keys(filters).filter(k=>!['q','saved'].includes(k)&&filters[k]).length||''} ${filtersOpen?'▴':'▾'}</button>
            <div id="os-facets" class="${filtersOpen?'os-expanded':''}">
            ${coverageControls(list)}
            ${summary('화면',options('screen'),filters.screen)}
            ${summary('주제',options('theme'),filters.theme)}
            ${summary('검토 상태',options('grade'),filters.grade)}
            ${summary('출처 묶음',['list',['C','재구성본'],['D','별도 목록']],filters.list)}
            </div>
            ${button('초기화','clear')}
        </div>
        <div class="os-actions os-pills">${button('★ 즐겨찾기 '+favorites.size, 'saved', '', '', filters.saved)}
            ${['기존 재사용','시범 제안','원문 후보','공식 대체','계약 검토'].map(g => button(g,'grade',g,'',filters.grade===g)).join('')}
        </div>
        <small>${esc(data.as_of)} 검토 기준 · 검색어는 기기 안에서만 처리합니다. 출처별 이용 허가와 실제 연결 상태는 다를 수 있습니다.</small>
    </div><div id="os-results"></div>`;
    $('os-query').oninput = e => { filters.q = e.target.value; page = 1; libraryResults(); };
    $('os-filter-toggle').onclick=()=>{
        filtersOpen=!filtersOpen;
        library();
        $('os-filter-toggle').focus({preventScroll:true});
    };
    for (const select of main.querySelectorAll('[data-os-filter]')) {
        select.onchange = () => { filters[select.dataset.osFilter] = select.value; show('library'); };
    }
    libraryResults();
}
views.set('library',{label:()=>'출처 찾기', render:library, results:libraryResults});
actions.set('clear', () => { filters=fresh(); show('library'); });
actions.set('grade', v => { filters.grade = v === filters.grade ? '' : v; show('library'); });
actions.set('saved', () => { filters.saved = !filters.saved; show('library'); });
actions.set('save', k => {
    if (!sources.has(k)) return;
    if (favorites.has(k)) favorites.delete(k); else favorites.add(k);
    const saved = JSON.stringify([...favorites]);
    store.set(favoritesKey,saved);
    const warning = store.get(favoritesKey,'') === saved ? '' : '이 창에서만 유지됩니다.';
    if (view === 'library') library();
    if (view === 'related') related();
    if (modal.open) refreshDetail();
    if (warning) notice(warning);
});
