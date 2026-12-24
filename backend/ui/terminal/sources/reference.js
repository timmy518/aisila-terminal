// Compare a small list of public identifiers, never names, locations or free text.
function publicReference(r) {
    if (!r||r.manual) return;
    const f=r.fields||{};
    if (['arxiv','crossref','openalex'].includes(r.provider)&&f.DOI)
        return ['DOI',String(f.DOI).toLowerCase()];
    if (['youtube','channel'].includes(r.provider)&&f['채널 ID']) return ['채널 ID',f['채널 ID']];
    if (r.provider==='nonprofit'&&f.EIN) return ['EIN',f.EIN];
    if (r.provider==='gleif'&&f.LEI) return ['LEI',f.LEI];
    if (f['법인 번호']&&(r.provider==='companies'||(r.provider==='opencorporates'&&f['관할']==='gb')))
        return ['영국 법인 번호',String(f['법인 번호']).toUpperCase()];
    if (r.provider==='ted'&&f['공고 번호']) return ['TED',f['공고 번호']];
}
function referenceGroups(rows) {
    const compared=new Map();
    for (const r of rows) {
        const ref=publicReference(r);
        if (!ref) continue;
        const key=JSON.stringify(ref);
        if (!compared.has(key)) compared.set(key,{ref,items:[]});
        compared.get(key).items.push(r);
    }
    return [...compared.values()].filter(group=>group.items.length>1);
}
function referencePanel(rows,current) {
    const groups=referenceGroups(rows).filter(g=>!current||g.items.includes(current));
    if (!groups.length) return '';
    return `<section class="os-box os-gap"><h3>${current?'자료실과 대조':'같은 식별자가 있는 기록'}</h3>
        <small>같은 식별자만 묶었습니다. 인용 관계, 기관의 공식 인증과 서로 독립된 근거인지는 원문에서 확인하세요.</small>
        ${groups.map(({ref,items})=>`<div class="os-box os-gap"><b>${esc(ref.join(' · '))}</b>
            ${items.map(r=>`<div class="os-row os-gap"><span>${esc(r.title)}</span>
                <small>${esc(sources.get(r.card).name)} · ${esc(r.date||'기준일 미제공')} ${r===current?'· 이번 조회':''}</small></div>`).join('')}
        </div>`).join('')}</section>`;
}
deskPanels.push(()=>referencePanel(evidence));
recordTools.push((r,i,result)=>{
    const current={...r,card:result.card,provider:result.service};
    const pins=evidence.filter(e=>e.provider!==current.provider||e.key!==r.key||e.retrieved!==result.retrieved);
    return referencePanel([...pins,current],current);
});
