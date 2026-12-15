function pickerOptions(s) {
    return services.map(v=>`<option value="${esc(v.name)}" ${s===v?'selected':''}>
        ${esc(v.label)}${v.ready?'':' · 설정 필요'}</option>`).join('');
}
function queryInput(s) {
    if (!s.choices) return '<input id="os-input" type="text" required maxlength="100" autocomplete="off" spellcheck="false">';
    return `<select id="os-input">${Object.entries(s.choices).map(([k,label])=>
        `<option value="${esc(k)}" ${sameRead(s)&&lastRead.choice===k?'selected':''}>${esc(label)}</option>`).join('')}</select>`;
}
function renderLookup() {
    const s=selectedService();
    if (!s) {
        main.innerHTML = '<div class="os-box">조회 목록을 받을 수 없습니다. '+button('다시 시도','reload-services')+'</div>';
        return;
    }
    const conditions = !s.approved ? '계약 확인 후 서버에서 이 서비스만 허용해야 합니다.' :
        !s.ready ? '해당 제공처의 인증값을 서버 보관함에 등록하세요.' : '';
    main.innerHTML = `<form class="os-box" id="os-reader">
        <div class="os-row"><h3>제공처에 직접 조회</h3><div class="os-actions">${cardButton(s.card)}
            ${button('설정 다시 확인','reload-services')}</div></div>
        <div class="os-toolbar os-gap"><label>제공처<select id="os-provider">${pickerOptions(s)}</select></label>
        <label class="os-query">${esc(s.hint)}${queryInput(s)}</label>
        <button type="submit" class="os-primary" ${!s.ready||readBusy?'disabled':''}>${readBusy?'조회 중…':'조회하기'}</button></div>
        <div class="os-actions">${outbound(s.docs,'이용 안내')}
            ${s.credential ? flag('서버 보관함 · '+s.credential) : flag('키 없이 조회')}
            ${s.contract?flag('별도 계약 · 요금 확인'):''}</div>
        ${s.schedule?'<p class="os-sub">조회한 공식 발행 목록과 통계는 이 서버의 공개자료 보관소에 남습니다.</p>':''}
        <p class="os-sub">조회 시 선택한 값만 해당 기관에 전송합니다. 개인 연락처·계정 정보·API 키는 입력하지 마세요.</p>
        ${conditions?`<p class="os-error">${esc(conditions)}</p>`:''}
        ${s.contract&&s.ready?'<label class="os-actions os-gap"><input id="os-charge" type="checkbox" required>이 1회 조회에 적용되는 계약 조건, 요금 및 할당량을 확인했습니다.</label>':''}
        ${formTools.map(fn=>fn(s)).join('')}</form>
        <div role="status" id="os-reader-note" class="os-error os-gap">${esc(readerError)}</div>
        ${sameRead(s)?resultPanel(lastRead):''}`;
    $('os-provider').onchange=e=>switchTo(e.target.value);
    if(readBusy) $('os-input').disabled=true;
    if ($('os-charge')) $('os-input').oninput=()=>{ $('os-charge').checked=false; };
    $('os-reader').onsubmit=e=>{e.preventDefault(); runReader(s);};
}
async function runReader(s) {
    if (!s.ready||readBusy||(s.contract&&!$('os-charge')?.checked)) return;
    const query=$('os-input').value.trim();
    if (!query) return;
    const ticket=++serial;
    readBusy=true;
    readerError='';
    lastRead=null;
    renderLookup();
    try {
        const response=s.contract
            ? await request('contract',{service:s.name,query,confirm:'check-cost-and-terms'})
            : await request('lookup',{service:s.name,query});
        if (ticket===serial) lastRead={...response,choice:s.choices?query:''};
    } catch (err) {
        if (ticket===serial && selectedService()?.name===s.name) readerError=err.message;
    } finally {
        if (ticket===serial) {
            readBusy=false;
            if (view==='lookup') renderLookup();
            else notice(lastRead?s.label+' 조회를 마쳤습니다.':readerError);
        }
    }
}
views.set('lookup',{label:()=> '직접 조회',render:renderLookup});
