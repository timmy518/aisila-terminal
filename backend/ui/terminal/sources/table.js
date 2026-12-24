const tableFrequencies={D:'일',W:'주',M:'월',Q:'분기',Y:'연'};
function tableForm(box) {
    box.innerHTML=`<h3>수치 검산</h3>
        <p>첫 행은 제목입니다. 날짜는 YYYY-MM-DD, 월은 YYYY-MM, 분기는 YYYY-Q1, 연은 YYYY 형식을 지원합니다.</p>
        <small>UTF-8 · 256 KiB · 2,000행 · 32열 이내입니다. 빈칸, NA, N/A, null, .. 및 단독 대시는 결측으로 봅니다.</small>
        <div class="os-toolbar os-gap"><label class="os-query">표 파일<input type="file" id="os-table-file" accept=".csv,.tsv,.txt"></label>
        <label>구분 기호<select id="os-delim"><option value=",">쉼표</option><option value="tab">탭</option>
        <option value=";">세미콜론</option></select></label></div>
        <label>표 입력<textarea id="os-data" rows="5" maxlength="262144" autocomplete="off" spellcheck="false"
            placeholder="기간,지수&#10;2026-01,105.1&#10;2026-02,103.4"></textarea></label>
        <div class="os-actions">${button('열 선택하기','table-parse','','os-primary')}${button('예제 채우기','table-sample')}</div>
        <div id="os-table-error" class="os-error" role="status"></div><div id="os-cols"></div><div id="os-checked"></div>`;
    const file=$('os-table-file'), raw=$('os-data'), delim=$('os-delim'), error=$('os-table-error');
    let ticket=0;
    function reset() { ticket++; $('os-cols').replaceChildren(); $('os-checked').replaceChildren(); error.textContent=''; }
    raw.oninput=()=>{file.value=''; reset();};
    delim.onchange=reset;
    file.onchange=async()=>{
        reset(); raw.value='';
        const key=ticket, selected=file.files[0];
        if (!selected) return;
        if (selected.size>262144) {error.textContent='256 KiB 이하 파일만 선택하세요.';return;}
        try {
            const bytes=await selected.arrayBuffer();
            if(!box.isConnected||key!==ticket) return;
            raw.value=new TextDecoder('utf-8',{fatal:true}).decode(bytes);
            delim.value=/\.tsv$/i.test(selected.name)?'tab':',';
            tableColumns();
        } catch {if(ticket===key) error.textContent='UTF-8 텍스트 파일을 확인하세요.';}
    };
}
function tableColumns() {
    const cols=$('os-cols'), raw=$('os-data').value, sep=$('os-delim').value;
    const summary=$('os-checked'), error=$('os-table-error');
    cols.replaceChildren(); summary.replaceChildren(); error.textContent='';
    try {
        if (new TextEncoder().encode(raw).length>262144) throw Error('UTF-8 기준 최대 256 KiB입니다.');
        const parsed=readTable(raw,sep==='tab'?'\t':sep);
        const opts=idx=>parsed.header.map((h,i)=>`<option value="${i}" ${idx===i?'selected':''}>${esc(h)}</option>`).join('');
        cols.innerHTML=`<form class="os-toolbar os-gap">
            <label>날짜 열<select id="os-col-date">${opts(0)}</select></label>
            <label>수치 열<select id="os-col-number">${opts(1)}</select></label>
            <label>주기<select id="os-col-freq">${Object.entries(tableFrequencies).map(([k,v])=>
                `<option value="${k}" ${k==='M'?'selected':''}>${v}</option>`).join('')}</select></label>
            <label>단위<input maxlength="16" id="os-col-unit" autocomplete="off" placeholder="예: 지수" required></label>
            <button class="os-primary" type="submit">검산하기</button></form>`;
        const form=cols.querySelector('form');
        form.oninput=()=>{summary.replaceChildren();error.textContent='';};
        form.onsubmit=e=>{
            e.preventDefault(); error.textContent=''; summary.replaceChildren();
            try {
                const freq=$('os-col-freq').value, unit=$('os-col-unit').value.trim();
                if(!/^[\p{L}\p{N}% .₩$€¥/·²³°-]{1,16}$/u.test(unit)) throw Error('단위는 16자 이내의 글자·숫자·단위 기호로 입력하세요.');
                const stats=measureTable(parsed,Number($('os-col-date').value),Number($('os-col-number').value),freq);
                drawTable(summary,stats,freq,unit);
            } catch(ex){error.textContent=ex.message;}
        };
    } catch(ex) { error.textContent=ex.message; }
}
function drawTable(box,stats,freq,unit) {
    const {rows,valid,sum,mean}=stats;
    const fmt=n=>n.toLocaleString('ko-KR',{maximumSignificantDigits:12});
    const info={card:localCard,service:'local',records:rows,retrieved:new Date().toISOString(),
        series:{id:'table',frequency:freq,period:tableFrequencies[freq],unit,label:'직접 검산',
            detail:'입력된 행만 계산했습니다. 지수·비율의 단순 합과 평균은 해석에 주의하세요.'}};
    box.innerHTML=`<div class="os-row os-tip"><strong>유효 ${valid}행 · 결측 ${rows.length-valid}행</strong>
        <span>단순 합계 ${esc(fmt(sum))} · 산술 평균 ${esc(fmt(mean))}</span></div>
        ${seriesPanel(info)}<div class="os-actions">${button('랩에 수치 저장','lab-add','','os-primary')}
        <small>파일명·표 원문·열 제목을 제외하고 날짜, 수치, 주기, 단위, 출처와 확인 시각을 저장합니다.</small></div>`;
    box.querySelector('[data-osa="lab-add"]').localSeries=info;
    $('os-plot-range').localSeries=info;
}
actions.set('table-parse',tableColumns);
actions.set('table-sample',()=>{
    const raw=$('os-data');
    if(raw.value&&!window.confirm('현재 입력을 예제로 교체할까요?')) return;
    $('os-delim').value=',';
    raw.value='기간,지수\n2026-01,105.1\n2026-02,103.4\n2026-03,NA\n2026-04,104.9';
    raw.oninput(); tableColumns();
});
localTools.set('table',{name:'표 검산',mount:tableForm,supports:[
    'format','clean','table','doc','series','catalog','viz','energy','grant','regional','trend','market','finance','gov','weatherhist']});
