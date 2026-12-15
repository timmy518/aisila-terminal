const isRegionalCenter = xy=>Array.isArray(xy) && xy.length===2 && xy.every(Number.isFinite)
    && Math.abs(xy[0])<=180 && Math.abs(xy[1])<=90;
recordTools.push((row,i,result)=>result.service==='places' && isRegionalCenter(row.center)
    ? button('관제에서 지역 보기','region',i) : '');
resultTools.push(result=>result.service==='places' ? `<div class="os-box os-actions">
    ${outbound('https://www.geonames.org/','GeoNames')} ${outbound('https://creativecommons.org/licenses/by/4.0/','CC BY 4.0')}
    <small>원자료의 지역 중심 좌표를 소수점 둘째 자리로 반올림했습니다.</small></div>` : '');
actions.set('region',async k=>{
    if (lastRead?.service!=='places') return;
    const center=lastRead.records[Number(k)]?.center;
    return focusRegion(center);
});
async function focusRegion(center) {
    if (!isRegionalCenter(center)) return;
    jump('atlas');
    await tabLoaded.atlas;
    if (!onPage('atlas') || tabState.atlas!=='ready') return;
    for (let i=0;i<80 && onPage('atlas');i++) {
        if (Atlas.focus('world', center[0], center[1], 8)) return;
        await new Promise(done=>setTimeout(done,150));
    }
    if (onPage('atlas') && $('at-msg')) $('at-msg').textContent='지도가 아직 준비되지 않았습니다. 공개자료에서 다시 시도하세요.';
}
