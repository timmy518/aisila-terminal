const cadence=h=>({0:'사용 안 함',6:'6시간',12:'12시간',24:'하루',168:'일주일'})[h];
const planTime=seconds=>seconds?new Date(seconds*1000).toLocaleString('ko-KR'):'아직 없음';
let planState=[], planRequest=0, planDraft;
function planForm() {
    const providers=services.filter(s=>s.schedule&&s.choices);
    const spec=providers.find(s=>s.name===planDraft?.service)||providers[0];
    if (!spec) return '<p>직접 조회 탭에서 서비스 상태를 확인하세요.</p>';
    const choice=Object.hasOwn(spec.choices,planDraft?.query)?planDraft.query:Object.keys(spec.choices)[0];
    const current=planState.find(item=>item.service===spec.name&&item.choice===choice);
    const hours=current?.hours||0;
    const option=(k,label,selected)=>`<option value="${esc(String(k))}" ${selected?'selected':''}>${esc(label)}</option>`;
    return `<div class="os-toolbar os-gap">
        <label>제공처<select id="os-plan-provider">${providers.map(p=>option(p.name,p.label,spec===p)).join('')}</select></label>
        <label class="os-query">자료<select id="os-plan-key">${Object.entries(spec.choices).map(([k,v])=>option(k,v,k===choice)).join('')}</select></label>
        <label>갱신 간격<select id="os-plan-hours">${[0,6,12,24,168].map(h=>option(h,cadence(h),hours===h)).join('')}</select></label>
        ${button('저장','save-plan','','os-primary')}</div>
        <small>현재 설정 · ${cadence(hours)}　저장하면 선택한 시간 후부터 서버가 조회합니다.</small>`;
}
function updateForm() {
    const slot=$('os-plan-slot');
    slot.innerHTML=planForm();
    if (!$('os-plan-provider')) return;
    $('os-plan-provider').onchange=e=>{ planDraft={service:e.target.value};updateForm(); };
    $('os-plan-key').onchange=e=>{ planDraft={service:$('os-plan-provider').value,query:e.target.value};updateForm(); };
}
async function planView() {
    const ticket=++planRequest;
    main.innerHTML='<div class="os-box" role="status">갱신 설정 확인 중…</div>';
    try {
        const result=await request('plans',{});
        if (ticket!==planRequest||view!=='plans') return;
        planState=result.items;
        main.innerHTML=`<div class="os-box">
            <div class="os-row"><h3>서버 정기 갱신 · ${planState.length}개 활성</h3>
                <div class="os-actions">${button('보관소','tab','history')}${button('상태 새로고침','tab','plans')}</div></div>
            <p>로그인한 사용자가 함께 쓰는 서버 설정입니다. 관보와 지정 통계만 선택할 수 있으며 기본값은 꺼짐입니다.</p>
            <div id="os-plan-slot"></div></div>
            <div class="os-grid">${planState.map((item,i)=>`<article class="os-card">
            <div class="os-row"><span class="os-kicker">${esc(item.label)}</span>${flag(cadence(item.hours))}</div>
            <h3>${esc(item.title)}</h3>
            <dl class="os-fields">${pair('최근 성공',planTime(item.updated))}${pair('다음 시도',planTime(item.due))}</dl>
            ${item.failures?`<p class="os-error">연속 실패 ${item.failures}회 · ${esc(item.problem)} · 간격을 늘려 재시도합니다.</p>`:''}
            <div class="os-actions">${button('간격 편집','choose-plan',i)}${button('갱신 중지','pause-plan',i)}</div>
            </article>`).join('')}</div>`;
        updateForm();
    } catch(err) {
        if (view==='plans'&&ticket===planRequest) main.innerHTML='<div class="os-box os-error">'+esc(err.message)+' '+button('다시 시도','tab','plans')+'</div>';
    }
}
async function savePlan(service,query,hours,el) {
    el.disabled=true;
    try {
        await request('schedule',{service,query,hours});
        planDraft={service,query};
        if (view==='plans') await planView();
        notice(hours?'정기 갱신 간격을 저장했습니다.':'갱신 중지 · 기존 보관본은 남습니다.');
    } catch(err) { notice(err.message); }
    finally { el.disabled=false; }
}
actions.set('save-plan',(_,el)=>savePlan($('os-plan-provider').value,$('os-plan-key').value,Number($('os-plan-hours').value),el));
actions.set('choose-plan',k=>{
    const item=planState[Number(k)];
    planDraft={service:item.service,query:item.choice};
    updateForm();
    $('os-plan-hours').focus();
});
actions.set('pause-plan',(k,el)=>{
    const item=planState[Number(k)];
    return savePlan(item.service,item.choice,0,el);
});
actions.set('plan-selection',()=>{
    planDraft={service:lastRead.service,query:lastRead.choice};
    show('plans');
});
views.set('plans',{label:()=> '정기 갱신',render:planView});
resultTools.push(result=>byService(result.service)?.schedule&&result.choice
    ? `<div class="os-actions os-gap">${button('이 자료의 갱신 설정','plan-selection')}${button('보관소','tab','history')}</div>` : '');
