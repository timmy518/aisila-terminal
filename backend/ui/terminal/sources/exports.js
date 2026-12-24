// Only user notes and reusable public references belong in a local export.
const reusable=s=>['gazette','statcan','vector','nyc'].includes(s);
function exportRows(records) {
    return records.map(r=>{
        const c=sources.get(r.card);
        const full=r.manual||reusable(r.provider);
        return {
            출처번호:r.card, 출처:c.name, 구분:r.manual?'직접 기록':full?'공식 공개자료':'출처 참고',
            기준일:r.date, 확인시각:r.retrieved, 제목:full?r.title:'',
            지표:r.series?.id||'', 주기:r.series?.period||'', 값:full&&Number.isFinite(r.value)?r.value:'',
            단위:r.series?.unit||'', 표시:full?r.flag||'':'',
            직접기록:r.manual?r.fields['직접 기록']||'':'',
            참고주소:(full?r.url:data.links[r.card]?.url)||''
        };
    });
}
function csvField(value) {
    if (Number.isFinite(value)) return String(value);
    let s=String(value??'').replace(/[\x00-\x1f\x7f]+/g,' ').trim();
    if (/^[=+\-@]/u.test(s.normalize('NFKC').replace(/[\p{Cf}\s]/gu,''))) s='문자 '+s;
    return '"'+s.replaceAll('"','""')+'"';
}
function makeCSV(rows) {
    const names=Object.keys(rows[0]);
    const lines=[names,...rows.map(r=>names.map(k=>r[k]))];
    return '\ufeff'+lines.map(row=>row.map(csvField).join(',')).join('\r\n')+'\r\n';
}
function saveFile(blob,name) {
    const link=document.createElement('a');
    link.href=URL.createObjectURL(blob);
    link.download=name;
    link.click();
    setTimeout(()=>URL.revokeObjectURL(link.href),60000);
}
deskTools.push(()=>evidence.length?`<div class="os-actions os-gap">
    ${button('출처표 CSV','desk-file','csv')} ${button('출처표 JSON','desk-file','json')}
    <small>직접 기록과 관보·공식 통계의 선택 항목을 내려받습니다. 그 외 조회분은 출처와 날짜만 포함합니다.</small></div>`:'');
actions.set('desk-file',kind=>{
    if (!evidence.length||!['csv','json'].includes(kind)) return;
    const rows=exportRows(evidence);
    const body=kind==='csv'?makeCSV(rows):JSON.stringify({scenario:exercise||null,rows},null,2);
    saveFile(new Blob([body],{type:kind==='csv'?'text/csv;charset=utf-8':'application/json'}),
        'AISiLa-references-'+new Date().toISOString().slice(0,10)+'.'+kind);
});
