// A check records that a person read a source. It never claims a positive match.
const reviewedCases=new Map();
const checklistStates=['미확인','원문 대조','범위 제한','자료 없음'];
function checkState(code,id) {
    return reviewedCases.get(code)?.get(id)||0;
}
function checklistControl(id) {
    if(!exercise) return '';
    const state=checkState(exercise,id);
    return `<div class="os-toolbar os-gap"><label>이 사례에서 확인한 범위<select data-check-id="${esc(id)}">
        ${checklistStates.map((v,i)=>`<option value="${i}" ${state===i?'selected':''}>${v}</option>`).join('')}
        </select></label></div>`;
}
function progressLabel(item) {
    const counts=checklistStates.map((_,v)=>item.ids.filter(id=>checkState(item.id,id)===v).length);
    return counts.map((n,i)=>checklistStates[i]+' '+n).join(' · ');
}
function progressPanel(item) {
    return `<div class="os-tip os-gap"><strong id="os-progress" role="status">${progressLabel(item)}</strong>
        <p>확인 상태는 이 사례에서만 유지됩니다. 출처별 이용 조건을 확인한 뒤 직접 표시하세요. 자료실과 점검 표시는 새로고침하면 지워집니다.</p>
        <div class="os-actions">${button('확인표 CSV','check-file',item.id)}${button('이 확인표 초기화','reset-review',item.id)}</div></div>`;
}
root.addEventListener('change',e=>{
    const id=e.target.dataset.checkId;
    if(!id||!exercise) return;
    const item=findCase(exercise), code=Number(e.target.value);
    if(!item?.ids.includes(id)||!checklistStates[code]) return;
    if(!reviewedCases.has(exercise)) reviewedCases.set(exercise,new Map());
    reviewedCases.get(exercise).set(id,code);
    $('os-progress').textContent=progressLabel(item);
});
actions.set('reset-review',k=>{
    if (exercise!==k || !window.confirm('이 사례의 확인 표시만 지울까요? 자료실에 담은 기록은 유지됩니다.')) return;
    reviewedCases.delete(k);
    show('desk',false);
});
actions.set('check-file',k=>{
    const item=findCase(k);
    if(!item || exercise!==k) return;
    const rows=item.ids.map(id=>{
        const card=sources.get(id);
        return {사례:k,주제:item.title,구분:id,기관:card.name,상태:checklistStates[checkState(k,id)],
            기준:item.key,비교할내용:card.a,확인할조건:card.guard,해석한계:item.lim};
    });
    saveFile(new Blob([makeCSV(rows)],{type:'text/csv;charset=utf-8'}),'AISiLa-'+k+'-review.csv');
});
