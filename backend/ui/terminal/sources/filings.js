// Reuse the Research snapshot. Do not start another EDGAR crawler or expose officers.
function issuerFilings(symbol, source) {
    if (!symbol || source?.source!=='sec' || !Array.isArray(source.rows)) return [];
    return source.rows.filter(r=>/^(?:10-[KQ]|8-K|20-F|40-F|6-K|S-[134]|F-[134])(?:\/A)?$/.test(r.form)
        && /^https:\/\/www\.sec\.gov\/Archives\/edgar\/data\/\d+\/\d+\/[a-zA-Z0-9_.-]+$/.test(r.link)
        && /^\d{4}-\d{2}-\d{2}$/.test(r.filed)).slice(0,15).map(r=>({
            key:r.link, card:'D090', title:symbol+' · '+r.form, provider:'sec-research',
            date:r.filed, url:r.link, fields:{'제출일':r.filed,'대상 기간':r.period||'미제공',
                '정정 여부':r.form.endsWith('/A')?'정정 공시':'일반 공시'}
        }));
}
let visibleFilings=[];
actions.set('open-filings',()=>{
    jump('research');
    document.querySelector('#rs-feed-mode [data-v="filings"]')?.click();
});
actions.set('pin-filing',k=>{
    const row=visibleFilings[Number(k)];
    if (!row) return;
    if (!evidence.some(e=>e.card===row.card&&e.url===row.url)) putEvidence({...row,retrieved:new Date().toISOString()});
    show('desk');
});
sections.push(c=>{
    if (c.id==='C67-09') return `<div class="os-box os-gap"><h3>SEDAR+ 제출본 대조</h3>
        <p>공식 검색에서 발행사·펀드 프로필과 문서 유형을 확인합니다. 원본과 정정본의 제출일, 대상 보고 기간을 별도로 기록하세요.</p>
        <div class="os-actions">${button('원본 기록','original')}${button('정정본 기록','amended')}</div></div>`;
    if (c.id!=='D090') return '';
    visibleFilings=issuerFilings(rsLoaded===rsSym?rsSym:'',rs.filings);
    return `<div class="os-box os-gap"><h3>리서치에 열린 SEC 기업 공시 · ${esc(rsSym)}</h3>
        <p>직접 확인한 기업 보고서만 가져옵니다. 목록이 비면 리서치에서 종목과 공시 출처를 확인하세요.</p>
        <div class="os-actions">${button('리서치 공시 열기','open-filings')}</div>
        ${visibleFilings.map((r,i)=>`<div class="os-box os-gap">
            <strong>${esc(r.title)} · ${esc(r.date)}</strong>
            <p>대상 기간 ${esc(r.fields['대상 기간'])}</p>
            <div class="os-actions">${officialRecordLink(r.url)}${button('+ 자료실','pin-filing',i)}</div></div>`).join('')}</div>`;
});
for (const [kind,label] of [['original','원본'],['amended','정정본']]) {
    actions.set(kind,()=>{
        detail('write','C67-09');
        $('os-fact-name').value=label+' · ';
        $('os-fact-date').setAttribute('aria-label','제출일');
        $('os-fact').placeholder='대상 보고 기간과 문서 번호 · 변경 내용';
        $('os-fact-name').focus();
    });
}
