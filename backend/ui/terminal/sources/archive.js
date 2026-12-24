let collections=[], archiveLoad=0;
async function historyView() {
    const ticket=++archiveLoad;
    main.innerHTML='<div class="os-box" role="status">서버에 보관한 목록을 확인합니다.</div>';
    try {
        const response=await request('collections',{});
        if (view!=='history'||ticket!==archiveLoad) return;
        collections=response.collections;
        main.innerHTML=`<div class="os-box">
            <div class="os-row"><h3>서버 보관소 · ${collections.length}개 목록</h3>
            <div class="os-actions">${button('직접 조회','tab','lookup')}${button('새로고침','tab','history')}</div></div>
            <p>최근 24시간 뉴스와 분리해 관보는 부문별 520건, 통계는 지표별 360개 기간까지 보관합니다.</p>
            <small>같은 서버를 쓰는 로그인 사용자에게 보입니다. 자유 입력 검색어와 외부 계정은 저장하지 않습니다.</small></div>
            ${collections.length?`<div class="os-grid">${collections.map((item,i)=>`<article class="os-card">
                <div class="os-row"><span class="os-kicker">${esc(item.label)}</span>${flag(item.count+'건')}</div>
                ${button(item.title,'archive-open',i,'os-link')}
                <span>변경 감지 ${item.revisions}회</span><small>마지막 조회 ${esc(item.saved)}</small>
                <div class="os-actions">${button('보관본 보기','archive-open',i)}${button('로컬 삭제','archive-confirm',i)}</div></article>`).join('')}</div>`:
                '<div class="os-box">아직 저장된 목록이 없습니다. 직접 조회에서 관보나 공식 통계를 선택하세요.</div>'}`;
    } catch (err) {
        if (view==='history'&&ticket===archiveLoad) main.innerHTML='<div class="os-box os-error">'+esc(err.message)+' '+button('다시 시도','tab','history')+'</div>';
    }
}
views.set('history',{label:()=> '보관소',render:historyView});
actions.set('archive-open',async(k,el)=>{
    const item=collections[Number(k)];
    if (!item||readBusy) return notice('진행 중인 조회가 끝난 뒤 다시 시도하세요.');
    if (!byService(item.service)) return notice('직접 조회에서 서비스 목록을 새로고침하세요.');
    el.disabled=true;
    const ticket=++archiveLoad;
    try {
        const data=await request('archive',{service:item.service,query:item.choice});
        if(view!=='history'||ticket!==archiveLoad) return;
        lastRead=data;
        switchTo(item.service);
    } catch (err) { notice(err.message); }
    finally { el.disabled=false; }
});
detailTypes.set('erase',k=>{
    const chosen=collections[Number(k)];
    return ['보관본 삭제 확인',`<h3>${esc(chosen.label)} · ${esc(chosen.title)}</h3>
        <p>이 서버에 저장된 이 목록의 ${chosen.count}개 항목과 수정 이력이 삭제됩니다. 복구할 수 없습니다.</p>
        <p>정기 갱신이 켜져 있다면 갱신을 먼저 중지하세요. 랩에 따로 추가한 자료는 유지됩니다.</p>
        <div class="os-actions os-gap">${button('취소','close')}${button('서버의 이 목록 삭제','archive-remove',k)}</div>`];
});
actions.set('archive-confirm',k=>detail('erase',k));
actions.set('archive-remove',async(k,el)=>{
    const item=collections[Number(k)];
    if (!item) return;
    el.disabled=true;
    try {
        await request('remove',{service:item.service,query:item.choice,confirm:'remove-local-copy'});
        if (lastRead?.archived && lastRead.service===item.service && lastRead.choice===item.choice) lastRead=null;
        if (view==='history') show('history');
        notice('보관소에서 삭제했습니다.');
    } catch (err) { modal.close(); notice(err.message); }
    finally { el.disabled=false; }
});
