let caseQuery = '', selectionOnly = false;
function caseResults() {
    const cases = data.cases.filter(x=>
        (!selectionOnly || x.ids.some(k=>compared.has(k))) &&
        matches(caseQuery, cleanTerm([x.id, x.title, x.screen, x.key, x.out, ...x.ids, ...x.ids.map(k=>sources.get(k).name)].join('|')))
    );
    const nav = pager(cases.length);
    $('os-case-list').innerHTML = nav + '<div class="os-grid">' + cases.slice((page-1)*size, page*size).map(x=>
        `<article class="os-card"><div class="os-row"><b class="os-kicker">${x.id} / ${esc(x.screen)}</b>${flag(x.path)}</div>
        ${button(x.title,'scenario',x.id,'os-link')}
        <p>${esc(x.out)}</p>${reviewedCases.has(x.id)?flag(progressLabel(x)):''}<small>${esc(x.lim)}</small><div class="os-actions">${x.ids.map(cardButton).join('')}</div>
        <div class="os-actions">${button('비교 기준','scenario',x.id)}${button('이 묶음 비교','group',x.id)}</div></article>`
    ).join('')+'</div>'+(cases.length>size ? nav : '');
}
function caseList() {
    main.innerHTML = `<div class="os-box os-toolbar">
        <label class="os-query">자료를 함께 읽는 방법
            <input id="os-case-q" type="search" maxlength="150" value="${esc(caseQuery)}" placeholder="관보, 법인, D096"></label>
        ${button('비교 중인 출처 포함','mine','', '',selectionOnly)}
        ${button('전체 사례','allCases')}</div><div id="os-case-list"></div>`;
    $('os-case-q').oninput = e => { caseQuery=e.target.value; page=1; caseResults(); };
    caseResults();
}
function findCase(k) { return data.cases.find(x=>x.id===k); }
detailTypes.set('scenario', k=>{
    const x = findCase(k);
    return [x.id+' '+x.title, `<dl>${pair('확인 기준',x.key)}${pair('표시할 결과',x.out)}${pair('한계',x.lim)}</dl>
        ${x.ids.map(id=>`<div class="os-box">${cardButton(id)} ${flag(sources.get(id).grade)}
        <p>${esc(sources.get(id).a)}</p><small>${esc(sources.get(id).guard)}</small></div>`).join('')}
        <div class="os-actions">${button('이 출처를 비교 목록에 담기','group',k,'os-primary')}${button('자료실에서 시작','use-case',k)}</div>`];
});
actions.set('mine',()=>{selectionOnly=!selectionOnly;show('cases');});
actions.set('allCases',()=>{selectionOnly=false;caseQuery='';show('cases');});
actions.set('group',k=>chooseSet(findCase(k).ids));
actions.set('scenario',k=>detail('scenario',k));
views.set('cases',{label:()=>'결합 사례 '+data.cases.length, render:caseList, results:caseResults});
