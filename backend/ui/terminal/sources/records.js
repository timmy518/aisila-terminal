function officialRecordLink(url) {
    if (!url) return '';
    try {
        const link = new URL(url);
        if (link.protocol!=='https:' || link.username || link.password || link.port) return '';
        return `<a href="${esc(link.href)}" target="_blank" rel="noreferrer noopener" referrerpolicy="no-referrer">원문 ↗ · ${esc(link.hostname)}</a>`;
    } catch { return ''; }
}
function fieldsOf(fields) {
    return Object.entries(fields||{}).filter(([,v])=>v!=null && v!=='')
        .map(([k,v])=>pair(k,String(v))).join('');
}
function resultGrid(rows, renderActions) {
    if (!rows.length) return '<div class="os-box">조건에 맞는 공개 자료가 없습니다.</div>';
    return `<div class="os-grid">${rows.map((r,i)=>`<article class="os-card">
        <div class="os-row"><span class="os-kicker">${esc(r.date||'날짜 미제공')}</span>${r.origin?flag(r.origin):''}</div>
        <h3>${esc(r.title)}</h3>
        <dl class="os-fields">${fieldsOf(r.fields)}</dl>
        <div class="os-actions">${officialRecordLink(r.url)}${renderActions?.(r,i)||''}</div>
    </article>`).join('')}</div>`;
}
function resultPanel(result) {
    return `<section class="os-gap">
        <div class="os-box os-row"><div><b>${esc(result.caption)} · ${result.records.length}건</b>
        <p class="os-sub">조회 시각 ${esc(result.retrieved)}</p></div>
        <div class="os-actions">${cardButton(result.card)}${button('결과 지우기','discard')}</div></div>
        ${resultTools.map(fn=>fn(result)).join('')}
        ${resultGrid(result.records,(r,i)=>recordTools.map(fn=>fn(r,i,result)).join(''))}</section>`;
}
actions.set('discard',()=>{
    serial++;
    lastRead=null;
    readerError='';
    renderLookup();
});
