function manualAllowed(card) {
    return card && !['계약 검토','상태 보류'].includes(card.grade)
        && !['breach','guide','privacy'].includes(card.code)
        && !forCard(card).some(s=>s.contract);
}
blocks.push(c=>manualAllowed(c) ? `<div class="os-actions">${button('자료실에 직접 기록','manual',c.id)}</div>`:'');
actions.set('manual',k=>{
    if (!manualAllowed(sources.get(k))) return notice('이 출처는 화면 안내와 원문 확인만 지원합니다.');
    detail('write',k);
});
detailTypes.set('write',k=>['직접 기록 · '+sources.get(k).name,`<form id="os-manual" data-source="${esc(k)}">
    <p>공개 자료의 문서명과 발표 내용만 짧게 남기세요. 개인 식별 정보·비공개 구독·인증값은 기록하지 마세요.</p>
    <div class="os-toolbar os-gap">
        <label class="os-query">공식 발표 또는 문서 제목<input id="os-fact-name" required maxlength="110" autocomplete="off"></label>
        <label>발표일<input id="os-fact-date" type="date" max="9999-12-31" required></label></div>
    <div class="os-toolbar"><label>대조할 사실 · 판본 · 단위<input id="os-fact" required maxlength="170" autocomplete="off"></label></div>
    <div class="os-actions"><button type="submit" class="os-primary">자료실에 추가</button>${button('취소','close')}</div>
    <div class="os-error" role="status" id="os-manual-error"></div></form>`]);
root.addEventListener('submit',event=>{
    if(event.target.id!=='os-manual') return;
    event.preventDefault();
    const card=event.target.dataset.source;
    const title=$('os-fact-name').value.trim(), note=$('os-fact').value.trim(), date=$('os-fact-date').value;
    if (!manualAllowed(sources.get(card))||!title||!note||!date||/@|:\/\/|(?:key|token|password)\s*[:=]|(?:\d[ -]?){10,}/iu.test(title+' '+note)) {
        $('os-manual-error').textContent='공개 문서의 제목과 날짜, 비교할 사실을 확인하세요. 주소·개인번호·인증값은 제외합니다.';
        return;
    }
    const now=new Date().toISOString();
    const msg=putEvidence({card,title,date,key:'manual-'+now,manual:true,retrieved:now,
        fields:{'직접 기록':note},url:data.links[card]?.related?'':data.links[card]?.url});
    if (msg.includes('최대')) { $('os-manual-error').textContent=msg; return; }
    show('desk');
    notice(msg);
});
