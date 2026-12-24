// Fill a related provider's input. A second explicit submit is required.
const nextLookups=[];
recordTools.push((r,i,result)=>nextLookups.filter(item=>item.match(r,result))
    .map(item=>button(item.label,'prefill',nextLookups.indexOf(item)+'/'+i)).join(''));
actions.set('prefill',key=>{
    const [index,n]=key.split('/').map(Number);
    const next=nextLookups[index], row=lastRead?.records[n];
    if (!row || !next?.match(row,lastRead) || !byService(next.target)) return;
    const value=next.extract(row);
    switchTo(next.target);
    $('os-input').value=value;
    $('os-input').focus();
    notice('입력 내용을 확인한 뒤 조회하세요.');
});
nextLookups.push({match:(r,rsp)=>rsp.service==='nonprofit'&&/^\d{9}$/.test(r.entityId),
    label:'연간 신고분 준비', target:'nonprofit',extract:r=>r.entityId});
nextLookups.push({match:(r,rsp)=>['companies','nonprofit'].includes(rsp.service) && !r.release,
    label:'법인명으로 LEI 확인',target:'gleif',extract:r=>r.title.slice(0,80)});

nextLookups.push({match:(r,rsp)=>rsp.service==='opencorporates' && r.jurisdiction==='gb' && /^[A-Z0-9]{6,10}$/.test(r.companyNo),
    label:'영국 원등록부에 번호 대조',target:'companies',extract:r=>r.companyNo});

nextLookups.push({match:r=>!!r.doi && r.doi.length<=100 && byService('crossref')?.card!==lastRead.card,
    label:'Crossref에서 DOI 대조',target:'crossref',extract:r=>r.doi});
nextLookups.push({match:(r,rsp)=>rsp.service==='arxiv'&&/v\d+$/.test(r.key),
    label:'최신 판본 확인 준비',target:'arxiv',extract:r=>r.key.replace(/v\d+$/,'')});

nextLookups.push({match:(r,rsp)=>rsp.service!=='openalex'&&!!r.doi&&r.doi.length<=100,
    label:'OpenAlex 대조 준비',target:'openalex',extract:r=>r.doi});
