// Read only already loaded headlines. Nothing is written back to News, alerts or the ticker.
function localPress(rows,query) {
    const terms=keywords(query);
    const groups=new Map();
    if (!terms.length) return [];
    for (const item of rows) {
        if (!Number.isFinite(item.ts) || item.ts<=0 || item.ts>1e11) continue;
        const title=String(item.ko||item.title||'').slice(0,220);
        const id=cleanTerm(item.title||title).replace(/[^\p{L}\p{N}]/gu,'');
        if (!id || !terms.every(t=>cleanTerm(title+' '+item.title).includes(t))) continue;
        const old=groups.get(id);
        if (!old) groups.set(id,{title,ts:item.ts,copies:1});
        else {
            old.ts=Math.min(old.ts,item.ts);
            old.copies++;
        }
    }
    return [...groups.values()].sort((a,b)=>a.ts-b.ts);
}
sections.push(c=>['C42-01','C42-03','C42-15','D029','D075','D076','D077','C04-21'].includes(c.id)?
    `<div class="os-actions os-gap">${button('현재 보도와 소셜 시점 대조','press')}</div>`:'');
actions.set('press',()=>detail('press',''));
detailTypes.set('press',()=>['보도·소셜 시점 대조',`<p>이미 불러온 범위만 검색합니다. 맨 앞 날짜는 이 목록 안에서 가장 이른 시각입니다.
    같은 제목은 묶고, 소셜은 건수와 시각만 대조합니다. 전체 보도량이나 최초 발행을 뜻하지 않습니다.</p>
    <div class="os-toolbar os-gap"><label>공개 사건·기관 발표 주제<input id="os-press-q" type="search" autocomplete="off" maxlength="100"></label></div>
    <div id="os-press-hits" aria-live="polite"></div>
    <div class="os-actions os-gap">${button('뉴스 화면','native','news')}${button('소셜·OSINT 화면','native','social')}</div>`]);
const pressTime=x=>new Date(x.ts*1000).toLocaleString('ko-KR');
root.addEventListener('input',event=>{
    if (event.target.id!=='os-press-q') return;
    const q=event.target.value, headlines=localPress(newsAll,q), posts=localPress(socAll,q);
    const count=(name,rows,total)=>`<div class="os-box"><b>${esc(name)} · 로드 ${total}건</b>
        <p>일치 제목 ${rows.length}개 · ${rows.length?esc(pressTime(rows[0]))+'부터':'표시할 자료 없음'}</p></div>`;
    $('os-press-hits').innerHTML=`<div class="os-grid">${count('보도',headlines,newsAll.length)}${count('소셜',posts,socAll.length)}</div>
        ${headlines.length&&posts.length?`<p>표시 범위에서 두 시작 시각의 간격 · ${Math.round(Math.abs(headlines[0].ts-posts[0].ts)/60)}분</p>`:''}
        ${headlines.slice(0,20).map(r=>`<div class="os-box"><small>${esc(pressTime(r))} · 같은 제목 ${r.copies}건</small>
            <p>${esc(r.title)}</p></div>`).join('')}`;
});
