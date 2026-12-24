let resultOffset=0, resultTerm='';
function resultPage(result) {
    const rows=result.records;
    const hits=rows.map((r,i)=>[r,i]).filter(([r])=>!resultTerm||
        matches(resultTerm,cleanTerm([r.title,r.date,...Object.values(r.fields||{})].join('|'))));
    const n=hits.length, count=24;
    if (resultOffset>=n||resultOffset<0) resultOffset=0;
    const visible=hits.slice(resultOffset,resultOffset+count);
    const range=n>0?(resultOffset+1)+'–'+(resultOffset+visible.length)+' / '+n:'0건';
    const head=`<div class="os-row os-gap"><strong role="status">${range}</strong>
        <div class="os-actions">${resultOffset?button('← 이전','more-records',resultOffset-count):''}
        ${n>resultOffset+count?button('다음 →','more-records',resultOffset+count):''}</div></div>`;
    return (rows.length>count || resultTerm ? head : '')+
        resultGrid(visible.map(([r])=>r),(r,i)=>recordTools.map(fn=>fn(r,visible[i][1],result)).join(''));
}
function resultList(result) {
    resultTerm='';
    resultOffset=0;
    return `${result.records.length>12?'<div class="os-toolbar os-gap"><label>이 결과에서 찾기<input id="os-in-results" type="search" maxlength="100" autocomplete="off" placeholder="발행일, 제목, 수치"></label></div>':''}
        <div id="os-result-cards">${resultPage(result)}</div>`;
}
root.addEventListener('input',event=>{
    if (event.target.id!=='os-in-results'||!lastRead) return;
    resultOffset=0;
    resultTerm=event.target.value;
    $('os-result-cards').innerHTML=resultPage(lastRead);
});
actions.set('more-records',k=>{
    resultOffset=Number(k);
    $('os-result-cards').innerHTML=resultPage(lastRead);
    $('os-result-cards').scrollIntoView({block:'nearest'});
});
