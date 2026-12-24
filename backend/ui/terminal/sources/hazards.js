const layerCards={'C60-15':'fires','D153':'fires','C60-33':'quakes','D096':'eonet'};
const layerLabels={fires:'NASA FIRMS · 최근 24시간 열점',quakes:'USGS · 최근 24시간 규모 2.5 이상 지진',eonet:'NASA EONET · 최근 자연재해'};
let hazardRows=[];
function summarizeHazards(kind, layer) {
    if (!layer) return [];
    const {cols,rows}=layer;
    const i=cols.indexOf('lon'), j=cols.indexOf('lat'), n=cols.indexOf('n'), m=cols.indexOf('mag');
    if (i<0||j<0||(kind==='fires'&&n<0)) return [];
    const cells=new Map();
    for (const row of rows) {
        if (!isRegionalCenter([row[i],row[j]])) continue;
        const x=Math.min(179,2*Math.floor(row[i]/2)+1), y=Math.min(89,2*Math.floor(row[j]/2)+1);
        const key=x+','+y, entry=cells.get(key)||{center:[x,y],count:0,high:null};
        const inc=kind==='fires'?row[n]:1;
        if (!Number.isSafeInteger(inc)||inc<1) continue;
        entry.count+=inc;
        if (kind==='quakes'&&Number.isFinite(row[m])) entry.high=entry.high===null?row[m]:Math.max(entry.high,row[m]);
        cells.set(key,entry);
    }
    return [...cells.values()].sort((a,b)=>b.count-a.count);
}
sections.push(c=>{
    const layer=layerCards[c.id];
    return layer ? `<div class="os-box os-gap">
        <b>${esc(layerLabels[layer])}</b><p>관제에서 이미 받은 자료를 2° 격자별로 합산합니다.
        ${layer==='eonet'?'EONET 사건은 위성 영상 판독 결과와 별개입니다.':''}</p>
        <div class="os-actions">${button('관제 집계 보기','hazards',c.id)}
        ${button('관제 열기','native','atlas')}</div></div>` : '';
});
actions.set('hazards',id=>detail('aggregate',id));
detailTypes.set('aggregate',id=>{
    const key=layerCards[id];
    const layer=typeof Atlas==='undefined'?null:Atlas.publicHazards?.(key);
    const title=layerLabels[key];
    if (!layer) return [title,`<p>관제에서 재난·환경의 ${{fires:'불 탐지',quakes:'지진',eonet:'자연재해'}[key]} 레이어를 켜고
        데이터가 표시된 뒤 다시 열어 주세요. 여기서는 새로 수집하지 않습니다.</p>${button('관제 열기','native','atlas')}`];
    const cells=summarizeHazards(key,layer);
    const date=new Date(layer.at).toISOString();
    hazardRows=cells.slice(0,20).map(({center,count,high})=>({
        key:key+'/'+center.join(',')+'/'+date, card:id, provider:'atlas-'+key,
        title:title, date, retrieved:date,center,fields:{'격자 중심':'경도 '+center[0]+'°, 위도 '+center[1]+'°',
            [key==='fires'?'열점 탐지 수':'사건 수']:String(count), '최대 규모':high===null?'':String(high)}
    }));
    return [title,`<p>지도 수신 시각 ${esc(date)} · ${cells.length}개 격자 · 전체 ${cells.reduce((n,r)=>n+r.count,0)}건 중 상위 20개 격자</p>
        <small>시각은 지도 수신 시점입니다. 열점 수만으로 산불 확정 또는 피해 규모를 판단할 수 없습니다.</small>
        ${resultGrid(hazardRows,(_,i)=>button('위치 보기','hazard-map',i)+button('+ 자료실','hazard-add',i))}`];
});
actions.set('hazard-map',k=>focusRegion(hazardRows[Number(k)]?.center));
actions.set('hazard-add',k=>{
    const row=hazardRows[Number(k)];
    if (row) { const msg=putEvidence(row); show('desk'); notice(msg); }
});
