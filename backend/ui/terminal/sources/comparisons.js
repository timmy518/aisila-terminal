const compared = new Set();
const compareButton = c => button(compared.has(c.id) ? '비교 제외' : '+ 비교', 'compare', c.id, '', compared.has(c.id));
extras.push(compareButton);
const matchingCases = ids => data.cases.filter(x => ids.every(k => x.ids.includes(k)));
const caseButton = j => button(j.title, 'scenario', j.id);
function compareSelection() {
    const cards = [...compared].map(k=>sources.get(k));
    const matches = cards.length ? matchingCases([...compared]) : [];
    const tr = (label, render) => `<tr><th scope="row">${label}</th>${cards.map(c=>`<td>${render(c)}</td>`).join('')}</tr>`;
    main.innerHTML = `<div class="os-box"><div class="os-row">
        <strong>출처 비교 · ${cards.length} / 5</strong>
        <div class="os-actions">${button('출처 찾기','tab','library')}${button('산불 사례','sample')}${button('자료실에서 대조','use-compared')}${
            cards.length ? button('선택 해제','unselect') : ''}</div></div>
        ${cards.length ? `<div class="os-table"><table>
        <thead><tr><th>출처</th>${cards.map(c=>`<th scope="col">${cardButton(c.id)}</th>`).join('')}</tr></thead><tbody>
        ${tr('검토 상태',c=>flag(c.grade)+' '+flag(c.screen))}
        ${tr('활용',c=>esc(c.a))}
        ${tr('교차 확인',c=>esc(c.b))}
        ${tr('대조 기준',c=>esc(c.join))}
        ${tr('제약',c=>esc(c.guard))}
        ${tr('관련 자료',c=>(c.partners || []).map(cardButton).join(' ') || '상태 재확인 필요')}
        ${tr('직접 연결',c=>matchingCases([c.id]).map(caseButton).join(' ') || '—')}
        ${tr('선택',compareButton)}</tbody></table></div>
        <div class="os-actions os-gap"><b>모두 포함한 사례 ${matches.length}개</b>${matches.map(caseButton).join(' ')}</div>
        ${cards.some(c=>compared.has(c.peer)) ? '<p class="os-tip">같은 서비스의 대응 후보가 있습니다. 독립된 두 근거로 세지 마세요.</p>' : ''}`
        : '<p>출처에서 비교를 누르거나 결합 사례에서 출처 묶음을 선택하세요.</p>'}</div>`;
}
views.set('compare',{label:()=> '비교 '+compared.size, render:compareSelection});
function chooseSet(ids) {
    compared.clear();
    for (const id of ids) if (sources.has(id) && compared.size < 5) compared.add(id);
    show('compare');
}
function selectionChanged(){
    renderTabs();
    if (view === 'compare') compareSelection();
    if (view === 'library') libraryResults();
    if (view === 'related') related();
    if (view === 'cases') caseResults();
    if (modal.open) refreshDetail();
}
actions.set('compare',k=>{
    if (compared.has(k)) compared.delete(k);
    else if (compared.size < 5) compared.add(k);
    else {
        const msg = '최대 5개까지 비교할 수 있습니다. 기존 선택을 하나 해제하세요.';
        if (modal.open) $('os-title').textContent = msg;
        else notice(msg);
        return;
    }
    selectionChanged();
});
actions.set('sample',()=>chooseSet(data.cases[0].ids));
actions.set('unselect',()=>chooseSet([]));
actions.set('partners',k=>chooseSet([k,...sources.get(k).partners]));
blocks.push(c=>{
    const cases = matchingCases([c.id]);
    return `<div class="os-actions">${c.partners ? button('이 세 출처 비교','partners',c.id) : ''}${button('비교 목록 보기','tab','compare')}</div>
        ${cases.length ? '<div class="os-actions">직접 연결한 사례 '+cases.map(caseButton).join(' ')+'</div>' : ''}`;
});
