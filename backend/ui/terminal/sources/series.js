function chartLayout(records) {
    const points=records.slice().reverse().map(r=>({
        value:Number.isFinite(r.value)?r.value:null, date:r.date,
        time:Date.parse(r.date+'T00:00:00Z'), text:r.fields['관측값'], flag:r.flag||''
    }));
    const values=points.map(p=>p.value).filter(Number.isFinite);
    if (!values.length || points.some(p=>!Number.isFinite(p.time))) return;
    const low=Math.min(...values), high=Math.max(...values);
    const start=points[0].time, span=points.at(-1).time-start;
    const mapped=points.map(p=>({...p,
        x:span?16+(p.time-start)*768/span:400,
        y:p.value===null?null:high>low?152-(p.value-low)*134/(high-low):85
    }));
    const path=mapped.map((p,i)=>p.y===null?'':(i&&mapped[i-1].y!==null?'L':'M')+p.x+' '+p.y).join(' ');
    return {points:mapped,low,high,path,count:values.length};
}
function seriesGraphic(layout,position) {
    const {points,low,high,path}=layout;
    const p=points[position];
    const format=value=>value.toLocaleString('ko-KR',{maximumSignificantDigits:8});
    const dots=points.filter(v=>v.y!==null).map(v=>`<circle cx="${v.x}" cy="${v.y}" r="2.5"/>`).join('');
    return `<div class="os-row"><span class="os-kicker">${esc(p.date)} · ${esc(p.text)} ${esc(p.flag)}</span>
        <span>최저 ${esc(format(low))}　최고 ${esc(format(high))}　유효 ${layout.count} / ${points.length}</span></div>
        <svg viewBox="0 0 800 170" preserveAspectRatio="none" role="img" aria-label="선택 기간의 관측값 추이">
        <path d="M16 18 H784 M16 85 H784 M16 152 H784" stroke="var(--border-dim)" stroke-dasharray="4 6" fill="none"/>
        <path d="${path}" stroke="var(--text-blue)" stroke-width="2" fill="none" vector-effect="non-scaling-stroke"/>
        <g fill="var(--text-blue)">${dots}</g>
        <path d="M${p.x} 6 V163" stroke="var(--text-accent)" stroke-width="1.2"/>
        ${p.y===null?'':`<circle cx="${p.x}" cy="${p.y}" r="5" fill="var(--text-accent)"/>`}</svg>`;
}
function seriesPanel(result) {
    const s=result.series;
    if (!s) return '';
    const layout=chartLayout(result.records);
    if (!layout) return '<div class="os-box">차트로 볼 수 있는 수치가 없습니다.</div>';
    const points=layout.points;
    return `<div class="os-box os-trend os-gap">
        <div class="os-row"><h3>${esc(s.label)} · ${esc(s.unit)}</h3>${flag(s.period)}</div>
        <p class="os-sub">${esc(s.detail)}</p>
        <div id="os-plot" aria-live="polite">${seriesGraphic(layout,points.length-1)}</div>
        <input aria-label="기간별 관측값 선택" type="range" min="0" max="${points.length-1}" value="${points.length-1}"
            id="os-plot-range" ${points.length===1?'disabled':''}>
        <div class="os-row"><small>${esc(points[0].date)}</small><small>${esc(points.at(-1).date)}</small></div>
    </div>`;
}
root.addEventListener('input',event=>{
    const plotted=event.target.localSeries||lastRead;
    if (event.target.id!=='os-plot-range'||!plotted?.series) return;
    const layout=chartLayout(plotted.records);
    if (layout) $('os-plot').innerHTML=seriesGraphic(layout,event.target.valueAsNumber);
});
resultTools.push(seriesPanel);
