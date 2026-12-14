// Compare like with like. Dates alone never imply a match or causality.
function evidenceGroups(rows) {
    const sets=new Map(), dates=new Map(), duplicates=new Set(), seen=new Set();
    for (const r of rows) {
        if (r.url && !r.manual) {
            const key=r.url+'\n'+r.key;
            if (seen.has(key)) duplicates.add(r.title);
            seen.add(key);
        }
        if (r.date) {
            const day=r.date.slice(0,10);
            if (!dates.has(day)) dates.set(day,new Set());
            dates.get(day).add(r.card);
        }
        if (!r.series || !Number.isFinite(r.value) || !r.date) continue;
        const s=r.series;
        const key=JSON.stringify([s.id,s.frequency,s.unit]);
        if (!sets.has(key)) sets.set(key,[]);
        sets.get(key).push(r);
    }
    const deltas=[];
    for (const observations of sets.values()) {
        observations.sort((a,b)=>a.date.localeCompare(b.date)||a.retrieved.localeCompare(b.retrieved));
        for (let i=1;i<observations.length;i++) {
            const a=observations[i-1],b=observations[i];
            deltas.push({a,b,delta:b.value-a.value,revision:a.date===b.date});
        }
    }
    return {deltas,duplicates,coincident:[...dates].filter(([,set])=>set.size>1)};
}
function groupPanel(){
    if (evidence.length<2) return '';
    const {deltas,duplicates,coincident}=evidenceGroups(evidence);
    const fmt=d=>d.toLocaleString('ko-KR',{maximumSignificantDigits:10,signDisplay:'exceptZero'});
    return `<section class="os-box os-gap">
        <h3>기준일과 관측값 대조</h3>
        ${duplicates.size?`<p class="os-tip">같은 원문·기록의 다른 조회본 · ${esc([...duplicates].join(' / '))}</p>`:''}
        ${coincident.map(([day,set])=>`<div class="os-actions">${flag(day)} ${[...set].map(cardButton).join('')}</div>`).join('')}
        <small>서로 다른 출처에서 표시 날짜가 같은 날은 ${coincident.length}개입니다. 발표일과 통계의 기준일은 다를 수 있습니다.</small>
        ${deltas.length?`<div class="os-grid os-gap">${deltas.map(({a,b,delta,revision})=>`<article class="os-card">
            <div class="os-row">${flag(revision?'동일 기간 판본 차이':'기간별 차이')}${esc(a.series.id)}</div>
            <strong>${esc(a.title)} · ${esc(fmt(delta))} ${esc(a.series.unit==='%'?'%p':a.series.unit)}</strong>
            <p>${esc(a.date)} · ${esc(String(a.value))} → ${esc(b.date)} · ${esc(String(b.value))}</p>
            ${revision?`<small>조회 시각 ${esc(a.retrieved)} → ${esc(b.retrieved)}</small>`:''}</article>`).join('')}</div>`:
        '<p>같은 지표·주기·단위의 관측값을 두 개 이상 담으면 변화량이 표시됩니다.</p>'}
        </section>`;
}
deskPanels.push(groupPanel);
