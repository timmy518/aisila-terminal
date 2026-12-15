function comparableNumbers(a,b,rate) {
    if(![a,b].every(Number.isFinite)) throw Error('비교할 두 수치를 모두 입력하세요.');
    const change=b-a;
    const relative=a>0&&!rate?100*(change/a):null;
    return {change,relative:Number.isFinite(relative)?relative:null};
}
function calculateRate(a,b,per) {
    if(!Number.isFinite(a)||a<0||!Number.isFinite(b)||b<=0||![100,1000,100000].includes(per))
        throw Error('분자는 0 이상, 분모는 0보다 큰 수로 입력하세요.');
    const value=a/b*per;
    if(!Number.isFinite(value)) throw Error('계산할 수 있는 범위를 넘었습니다.');
    return value;
}
function quantityTool(box) {
    box.innerHTML=`<h3>같은 지표와 집계 기준 대조</h3>
        <p>같은 통화·단위·주기·범위의 수치를 선택하세요. 비율을 비교할 때는 백분율로 입력하세요.</p>
        <form class="os-toolbar os-gap">
            <label>비교 방식<select id="os-unit-mode"><option value="delta">변화량·증감률</option>
                <option value="rate">백분율 차이 (%p)</option><option value="100">구성비 (%)</option>
                <option value="1000">1천 단위당</option><option value="100000">10만 단위당</option>
            </select></label>
            <label><span id="os-x-name">기준값</span><input type="text" autocomplete="off" required maxlength="30" inputmode="decimal" id="os-x"></label>
            <label><span id="os-y-name">비교값</span><input type="text" autocomplete="off" required maxlength="30" inputmode="decimal" id="os-y"></label>
            <button type="submit" class="os-primary">계산</button>
        </form>
        <div class="os-tip" id="os-answer" role="status">분자와 분모는 같은 지역과 기준 기간을 사용하세요.</div>`;
    const form=box.querySelector('form'), out=$('os-answer'), mode=$('os-unit-mode');
    const format=n=>n.toLocaleString('ko-KR',{maximumSignificantDigits:10});
    form.oninput=()=>out.replaceChildren();
    mode.onchange=()=>{
        const fraction=Number(mode.value)>0;
        $('os-x-name').textContent=fraction?'분자':'기준값';
        $('os-y-name').textContent=fraction?'분모':'비교값';
        $('os-x').value=$('os-y').value='';
        out.replaceChildren();
    };
    form.onsubmit=e=>{
        e.preventDefault();
        const a=tableNumber($('os-x').value.trim()),b=tableNumber($('os-y').value.trim());
        try {
            const per=Number(mode.value);
            if (per>0) {
                const value=calculateRate(a,b,per);
                if(per===100&&a>b) throw Error('구성비를 계산할 때는 분자가 전체보다 클 수 없습니다.');
                out.textContent=per===100?'구성비 '+format(value)+'%':format(per)+' 단위당 '+format(value);
                return;
            }
            const rate=mode.value==='rate', result=comparableNumbers(a,b,rate);
            out.textContent=rate?'백분율 차이 '+format(result.change)+'%p':'변화량 '+format(result.change)+
                (result.relative===null?' · 분모 또는 수치 범위 때문에 증감률을 생략합니다.':' · 증감률 '+format(result.relative)+'%');
        } catch(err){out.textContent=err.message;}
    };
}
localTools.set('quantity',{name:'변화량·비율',mount:quantityTool,supports:[
    'table','catalog','series','regional','port','flight','market','energy','finance','grant','proc','chain',
    'brand','weatherhist','estate','nonprofit','trend','ads','incident','coalt','transport','fund']});
