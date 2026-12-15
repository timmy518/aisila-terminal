// Only the visible form owns input files and text. Never put them in a provider request.
const localTools=new Map();
let localTab='table', localCard='';
function renderLocal() {
    $('os-local')?.dispose?.();
    const current=localTools.get(localTab);
    main.innerHTML=`<section class="os-box"><div class="os-row">
        <h3>브라우저 안에서 확인</h3><div class="os-actions">
            ${localCard?cardButton(localCard):''}${button('입력 모두 지우기','local-reset')}</div></div>
        <p>사용 권한이 있는 공개 자료 또는 본인 파일만 선택하세요. 파일은 서버로 전송하지 않습니다.</p>
        <small>도구나 화면을 바꾸면 입력과 결과를 지웁니다. 랩에 직접 추가한 수치는 이 브라우저에 남습니다.</small>
        ${exercise?button('자료실로 돌아가기 · '+findCase(exercise).title,'tab','desk'):''}
        <div class="os-actions">${[...localTools].map(([id,t])=>button(t.name,'local-tool',id,'',id===localTab)).join('')}</div>
        </section><section class="os-box os-gap" id="os-local"></section>`;
    current.mount($('os-local'));
}
function closeLocal() {
    if (view==='local'&&data) { localCard=''; renderLocal(); }
}
function localButtons(c) {
    if(!c||c.grade==='상태 보류') return '';
    return [...localTools].filter(([,t])=>t.supports.includes(c.code)).map(([k,t])=>button(t.name,'local-open',k+'|'+c.id)).join('');
}
blocks.push(c=>localButtons(c));
views.set('local',{label:()=>'문서·표',render:renderLocal});
actions.set('local-tool',k=>{if(localTools.has(k)){localTab=k;show('local');}});
actions.set('local-open',k=>{
    const [tool,id]=k.split('|');
    if(!localTools.has(tool)||!sources.has(id)) return;
    localCard=id; localTab=tool; show('local');
});
actions.set('local-reset',()=>{localCard='';show('local');});
new MutationObserver(()=>{if(!root.classList.contains('active')) closeLocal();})
    .observe(root,{attributes:true,attributeFilter:['class']});
window.addEventListener('pagehide',closeLocal);
