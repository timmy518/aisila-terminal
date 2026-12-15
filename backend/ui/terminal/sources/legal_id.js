function legalId(value) {
    if(!/^[A-Za-z0-9]{18}[0-9]{2}$/.test(value.trim())) return '';
    const code=value.trim().toUpperCase();
    let rem=0;
    for (const c of code.slice(0,18)) {
        const v=parseInt(c,36);
        rem=(rem*(v<10?10:100)+v)%97;
    }
    return Number(code.slice(18))===98-(rem*100)%97 ? code : '';
}
function legalIdForm(box) {
    box.innerHTML=`<h3>법인 식별자 LEI의 전사 오류 확인</h3>
        <p>공식 자료에 공개된 법인의 20자리 LEI만 입력하세요. 첫 18자와 끝의 검증 숫자 2개를 대조합니다.</p>
        <form class="os-toolbar os-gap"><label class="os-query">법인의 LEI
            <input id="os-lei" type="text" maxlength="20" autocomplete="off" spellcheck="false" required></label>
            <button type="submit" class="os-primary">검증 숫자 확인</button></form>
        <div role="status" class="os-tip" id="os-lei-check">실제 등록 여부, 법인 상태, 제재 여부는 판정하지 않습니다.</div>`;
    const field=$('os-lei'),out=$('os-lei-check'),form=box.querySelector('form');
    form.oninput=()=>out.replaceChildren();
    form.onsubmit=e=>{
        e.preventDefault();
        const code=legalId(field.value);
        out.textContent=code?'검증 숫자가 일치합니다. 공식 등록부에서 명칭과 관할도 대조하세요.':
            '형식 또는 검증 숫자가 다릅니다. 등록부 원문을 다시 확인하세요.';
        if(code&&byService('gleif')) {
            const prep=document.createElement('button');
            prep.type='button';prep.textContent='GLEIF에 입력만 하기';
            prep.onclick=()=>{switchTo('gleif');$('os-input').value=code;notice('직접 조회를 누를 때까지 외부에 전송하지 않습니다.');};
            out.append(' ',prep);
        }
    };
}
localTools.set('entity',{name:'법인 LEI',mount:legalIdForm,supports:['co','coalt','fund','sanctions','proc']});
