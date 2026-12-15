const detailTypes = new Map();
function detail(type, id) {
    if (!modal.open) historyStack = [];
    historyStack.push([type,id]);
    if (historyStack.length > 32) historyStack.shift();
    refreshDetail();
    if (!modal.open) modal.showModal();
    $('os-detail-body').scrollTop = 0;
}
function refreshDetail() {
    const [type,id] = historyStack.at(-1);
    const [title, body] = detailTypes.get(type)(id);
    $('os-title').textContent = title;
    $('os-detail-body').innerHTML = body;
    modal.querySelector('[data-osa="back"]').hidden = historyStack.length <= 1;
}
detailTypes.set('card', k => {
    const c = sources.get(k);
    return [c.id+'  '+c.name, `<div class="os-actions">${flag(c.grade)} ${flag(c.screen)} ${flag(c.theme)}
        ${favButton(k)}${extras.map(fn=>fn(c)).join('')}</div>
        <dl>${pair('단독 활용',c.a)}${pair('교차 확인',c.b)}${pair('비교 기준',c.join)}
        ${pair('확인할 조건',c.guard)}${pair('원본 구분',c.id.startsWith('C') ? '공개 재구성본' : '별도 도구 목록')}
        ${c.price ? pair('비용',c.price+' · 실제 조건은 제공처에서 확인') : ''}</dl>
        ${c.peer ? '<div class="os-actions">다른 목록의 대응 후보 '+cardButton(c.peer)+'</div>' : ''}
        ${c.grade==='상태 보류'
            ? '<div class="os-tip">제공 여부와 이용 조건을 다시 확인할 때까지 원문·직접 조회·자료 기록 연결을 보류합니다.</div>'
            : sections.map(fn=>fn(c)).join('')}
        ${c.partners ? `<div class="os-box os-gap"><b>함께 볼 출처</b><div class="os-actions">
           ${c.partners.map(cardButton).join('')}</div><p>${esc(c.pairTask)}</p><small>${esc(c.pairCaution)}</small></div>` : ''}
        ${c.grade==='상태 보류'?button('비교 목록 보기','tab','compare'):blocks.map(fn=>fn(c)).join('')}`];
});
actions.set('card',k=>detail('card',k));
actions.set('close',()=>modal.close());
actions.set('back',()=>{
    if (historyStack.length>1) { historyStack.pop(); refreshDetail(); $('os-detail-body').scrollTop=0; }
});
