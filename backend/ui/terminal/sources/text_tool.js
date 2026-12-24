function compareDocuments(box) {
    box.innerHTML=`<h3>공지·기사·문헌 변경점</h3>
        <p>수정 공지는 같은 순서의 줄을 맞춥니다. 언어가 다르면 용어와 숫자 표기를 대조하세요.</p>
        <form><div class="os-grid os-gap">${['기준 문서','비교 문서'].map((name,i)=>`<div><label>${name} · 500줄 / 60,000자
        <textarea id="os-doc-${i}" rows="7" maxlength="60000" required spellcheck="false" autocomplete="off"></textarea></label>
        <div class="os-toolbar"><label>확인할 용어 (선택)<input id="os-term-${i}" maxlength="90" autocomplete="off"></label></div></div>`).join('')}</div>
        <div class="os-actions"><button type="submit" class="os-primary">문서 대조</button>
        <label><input id="os-doc-space" type="checkbox"> 줄 안의 연속 공백과 앞뒤 공백 무시</label></div></form>
        <div id="os-doc-result" role="status"></div>`;
    const output=$('os-doc-result'), form=box.querySelector('form');
    form.oninput=()=>output.replaceChildren();
    form.onsubmit=e=>{
        e.preventDefault();
        const a=$('os-doc-0').value, b=$('os-doc-1').value;
        try {
            const delta=reviewText(a,b,$('os-doc-space').checked);
            const numbers=numericReview(a,b);
            const one=$('os-term-0').value.trim(), two=$('os-term-1').value.trim();
            const terms=(one||two)?`<p>기준 용어 ${esc(one||two)} · ${countTerm(a,one||two)}회 / 비교 용어 ${esc(two||one)} · ${countTerm(b,two||one)}회</p>`:'';
            output.innerHTML=`<section class="os-tip os-gap"><b>공통 ${delta.equal}줄 · 삭제 ${delta.dropped}줄 · 추가 ${delta.added}줄</b>
                ${terms}<p>등장 횟수가 다른 수치 표기 ${numbers.length}개</p>
                <small>공백·날짜·구두점에 따라 숫자가 다르게 잡힐 수 있습니다. 용어는 부분 일치입니다. 번역의 정확성은 원문과 대조하세요.</small>
                <div class="os-actions">${numbers.slice(0,24).map(([v,n])=>flag(v+' · '+(n>0?'기준':'비교')+'에서 '+Math.abs(n)+'회 더 등장')).join('')}</div>
                ${numbers.length>24?'표시 한도 24개를 넘었습니다.':''}</section>
                <div class="os-gap">${delta.changes.map(d=>`<div class="os-line"><b>${d.side} ${d.num}행</b><pre dir="auto">${esc(d.line)||' '}</pre></div>`).join('')}</div>`;
        } catch(ex){output.textContent=ex.message;}
    };
}
localTools.set('text',{name:'문서 대조',mount:compareDocuments,supports:[
    'archive','brief','notes','translation','doc','opensource','notice','media','paper','gaz','research',
    'law','gov','brand','ads','format','clean','verify','fact','search','press','broadcast','rss','geo','logis']});
