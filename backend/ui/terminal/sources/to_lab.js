function labSnapshot(result) {
    const s=result.series;
    const freq=({D:'D',W:'W',M:'M',Q:'Q',Y:'A'})[s?.frequency];
    if (!freq || !result.records.some(r=>Number.isFinite(r.value))) return null;
    const points=result.records.slice().reverse();
    return {
        key:'paste:osint:'+s.id+':'+result.retrieved,
        name:s.label+' ('+s.unit+') · '+s.id, unit:s.unit, freq,
        dates:points.map(r=>r.date), values:points.map(r=>Number.isFinite(r.value)?r.value:null),
        source:{card:result.card,service:result.service,asOf:result.retrieved,
            flags:points.map(r=>r.flag||''), releases:points.map(r=>r.release||'')}
    };
}
resultTools.push(result=>{
    if (!result.series) return '';
    if (!labSnapshot(result)) return '<div class="os-box">유효한 관측값과 랩이 지원하는 주기(일·주·월·분기·연)가 필요합니다.</div>';
    return `<div class="os-box os-actions">${button('랩 작업판에 추가','lab-add','','os-primary')}
        <small>현재 조회분을 이 브라우저에 저장합니다. 이후 발표되는 자료는 자동 반영되지 않습니다.</small></div>`;
});
actions.set('lab-add',async(_,el)=>{
    const snap=labSnapshot(el.localSeries||lastRead);
    if (!snap) return;
    el.disabled=true;
    try {
        labOpen();
        await tabLoaded.lab;
        if (tabState.lab!=='ready') throw Error();
        if (!onPage('osint') || !el.isConnected) return;
        Lab.addPublicSeries(snap);
        jump('lab');
    } catch { notice('랩을 불러오지 못했습니다. 연결을 확인하고 다시 시도하세요.'); }
    finally { el.disabled=false; }
});
