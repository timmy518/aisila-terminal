// Indicative coverage refers to the data, not the provider's headquarters.
const jurisdictions = [
    ['캐나다',/^(C7[67]-|C67-0[789]|C59-0[69]|C61-13|C74-0[56])/],
    ['미국',/^(C51-05|C60-(29|34|36)|C61-12|C68-(05|12|21|22|23)|C69-|C74-0[23]|C75-(09|10|46)|D09[01]|D11[78]|D182)/],
    ['영국',/^(C60-(30|42)|C59-0[17]|C68-07|D089|C48-05)/],
    ['유럽연합',/^(D119|C61-07)/],
    ['인도',/^C61-14/],
    ['여러 국가',/^(D(023|028|030|044|047|088|094|095|096|097|104|112|121|152|153|155|181|183)|C12-|C47-|C48-0[12]|C48-19|C51-13|C60-(01|02|05|11|15|23|27|33|35)|C61-01|C68-10)/]
];
const scopeOf=c=>c.id==='C77-18'||c.id==='D044'?'미국':jurisdictions.find(([,re])=>re.test(c.id))?.[0]||'범위 확인';
function accessOf(c) {
    const ref=data.links?.[c.id];
    const native=c.grade==='기존 재사용';
    const adapters=forCard(c);
    const list=[native?'기존 화면':'',ref?(ref.related?'주제별 대안':'제공처 이동'):'보류'];
    if (adapters.length) list.push('직접 조회',adapters.some(s=>s.ready)?'조회 가능':'설정 필요');
    if (adapters.some(s=>s.schedule)) list.push('정기 갱신');
    if (adapters.some(s=>s.contract)||c.grade==='계약 검토') list.push('계약 확인');
    if (protectionButton(c)) list.push('보호 점검표');
    if (localButtons(c)) list.push('문서·표');
    if (c.partners?.length) list.push('결합 추천');
    return list.filter(Boolean);
}
function coverageControls(list) {
    return summary('자료 지역',['region',...unique(list.map(scopeOf))],filters.region)+
        summary('사용 방식',['access',...unique(list.flatMap(accessOf))],filters.access);
}
sections.push(c=>`<div class="os-actions os-gap">${flag(scopeOf(c))}${accessOf(c).map(flag).join('')}
    <small>목록 검토일 ${esc(data.as_of)} · 현재 제공 여부와 비용은 별도 확인</small></div>`);
