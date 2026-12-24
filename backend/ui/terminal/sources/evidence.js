// Deliberately in memory. A source card is a lead, not corroboration.
const evidence=[];
const deskTools=[], deskPanels=[];
let exercise='';
function pinsFor(id) {
    const source=sources.get(id);
    return evidence.filter(e=>e.card===id || e.card===source?.peer);
}
function putEvidence(row) {
    if (evidence.some(item=>item.card===row.card && item.key===row.key && item.retrieved===row.retrieved))
        return '이미 담은 자료입니다.';
    if (evidence.length>=30) return '자료실에 최대 30건을 담을 수 있습니다.';
    evidence.push(row);
    renderTabs();
    return '자료실에 추가했습니다.';
}
function selectEvidence(result,row) {
    const spec=byService(result.service);
    if (!spec || spec.contract) return;
    return {
        card:result.card, provider:result.service, key:row.key, title:row.title, date:row.date,
        retrieved:result.retrieved, fields:{...row.fields}, url:row.url, value:row.value,
        series:result.series, release:row.release, flag:row.flag
    };
}
recordTools.push((row,i,result)=>byService(result.service)?.contract?'':button('+ 자료실','pin',i));
actions.set('pin',k=>{
    const row=lastRead?.records[Number(k)];
    if (!row) return;
    const entry=selectEvidence(lastRead,row);
    if (entry) notice(putEvidence(entry));
});
actions.set('unpin',k=>{
    evidence.splice(Number(k),1);
    show('desk',false);
});
actions.set('clear-board',()=>{
    if (!window.confirm('자료실 기록과 모든 결합 사례의 확인 표시를 지울까요?')) return;
    reviewedCases.clear();
    evidence.length=0;
    exercise='';
    show('desk');
});
actions.set('use-case',k=>{
    exercise=k;
    show('desk');
});
actions.set('use-compared',()=>{
    exercise='';
    show('desk');
});
function checklist(ids) {
    return ids.map(id=>{
        const c=sources.get(id), list=forCard(c);
        return `<div class="os-box"><div class="os-row">
            <div class="os-actions">${cardButton(id)} ${flag(pinsFor(id).length+'건')}</div>
            <div class="os-actions">${list.map(s=>button(s.ready?'조회 · '+s.label:'조건 확인','reader',s.name)).join('')}
            ${localButtons(c)}${protectionButton(c)}${manualAllowed(c)?button('직접 기록','manual',id):''}</div></div>
            <p>${esc(c.a)}</p><small>${esc(c.guard)}</small>${checklistControl(id)}</div>`;
    }).join('');
}
function desk() {
    const selected=findCase(exercise);
    const ids=selected ? selected.ids : [...compared];
    const eids=[...new Set(evidence.map(e=>e.card))];
    const cross=eids.length>=2 ? matchingCases(eids):[];
    const ordered=evidence.map((r,i)=>[r,i]).sort(([a],[b])=>b.date.localeCompare(a.date));
    main.innerHTML=`<div class="os-box"><div class="os-row"><h3>자료실 · ${evidence.length} / 30</h3>
        <div class="os-actions">${button('결합 사례 고르기','tab','cases')}${button('비교 중인 출처 사용','use-compared')}
        ${button('조회하기','tab','lookup')}${evidence.length?button('비우기','clear-board'):''}</div></div>
        <p>조회 결과의 ‘+ 자료실’ 또는 직접 기록으로 출처와 기준일을 대조합니다. 새로고침하면 이곳의 기록이 사라집니다.</p>
        <small>동일 기관·서비스·전재본은 독립 근거로 세지 마세요. 표시한 날짜의 의미는 출처별로 다릅니다.</small>
        <div class="os-actions">${deskTools.map(fn=>fn()).join('')}</div>
        ${cross.length?`<div class="os-actions">관련 사례 ${cross.map(caseButton).join(' ')}</div>`:''}</div>
        ${ids.length?`<section class="os-box os-gap"><div class="os-row"><h3>${esc(selected?.title||'비교 중인 출처')}</h3>
            ${flag(ids.filter(k=>pinsFor(k).length).length+' / '+ids.length+' 출처에 자료 있음')}</div>
            ${selected?`<p>${esc(selected.key)} · ${esc(selected.out)}</p><small>${esc(selected.lim)}</small>`:''}
            ${selected?caseTools(selected)+progressPanel(selected):''}
            <div class="os-grid os-gap">${checklist(ids)}</div></section>`:''}
        ${deskPanels.map(fn=>fn()).join('')}
        <div class="os-grid os-gap">${ordered.map(([row,i])=>`<article class="os-card">
            <div class="os-row">${cardButton(row.card)} ${flag(row.date||'날짜 미확인')}</div>
            <h3>${esc(row.title)}</h3>
            <dl class="os-fields">${fieldsOf(row.fields)}</dl>
            <small>${row.manual?'사용자 기록':'조회'} · ${esc(row.retrieved)}</small>
            <div class="os-actions">${officialRecordLink(row.url)}${button('자료실에서 빼기','unpin',i)}</div></article>`).join('')}</div>`;
}
views.set('desk',{label:()=> '자료실 '+evidence.length,render:desk});
