// Session-only completion markers. No account names, passwords or breach details.
const protectionLists=[
    ['본인 계정',[
        '서비스의 공식 안내와 본인 계정 알림 확인',
        '공식 복구 절차와 재사용 없는 비밀번호 변경 검토',
        '로그인 세션 종료와 복구 수단 점검',
        '2단계 인증 설정 확인']],
    ['승인된 조직',[
        '권한과 도메인 소유 확인을 담당자와 완료',
        '제공처 공지와 내부 대응 창구 확인',
        '해당 서비스의 접근 권한과 인증 정보 교체 검토',
        '담당 부서에 처리 여부 확인']],
    ['자료 공개 전',[
        '이용·변경·재배포 조건 및 필요한 표시 확인',
        '문서 내용과 숨겨진 주석·파일 속성 검토',
        '이름·얼굴·위치·계정·키와 비공개 주소 노출 확인',
        '공개용 사본을 다시 열어 최종 검토']]
];
const marks=protectionLists.map(([,checks])=>checks.map(()=>false));
const finished=protectionLists.map(()=>'');
function checkedAt(i) {
    const count=marks[i].filter(Boolean).length;
    return count+' / '+marks[i].length+(finished[i]?' · 본인 확인일 '+finished[i]:'');
}
function safetyPanel() {
    return `<section class="os-box os-gap"><div class="os-row"><h3>직접 확인한 항목</h3>
        <div class="os-actions">${button('파일 확인','local-tool','file')}${button('사진 가리기','local-tool','cover')}
        ${button('표시 지우기','reset-checks')}</div></div>
        <small>진행 상황은 새로고침하면 지워집니다. 선택은 본인의 확인 표시이며 침해 판단이나 공개 승인에 해당하지 않습니다.</small>
        <div class="os-grid os-gap">${protectionLists.map(([title,items],i)=>`<div class="os-card">
            <h3>${title}</h3><span class="os-kicker" id="os-safe-${i}" role="status">${checkedAt(i)}</span>
            ${items.map((item,j)=>`<label><input type="checkbox" autocomplete="off" data-safety="${i},${j}" ${marks[i][j]?'checked':''}> ${item}</label>`).join('')}
        </div>`).join('')}</div>
        <div class="os-actions">${cardButton('D009')}
        ${outbound('https://haveibeenpwned.com/FAQs','본인·조직 점검 범위')}
        ${outbound('https://consumer.ftc.gov/articles/how-recover-your-hacked-email-or-social-media-account','계정 복구 안내')}
        </div></section>`;
}
root.addEventListener('change',e=>{
    if (!e.target.dataset.safety) return;
    const [i,j]=e.target.dataset.safety.split(',').map(Number);
    marks[i][j]=e.target.checked;
    const d=new Date();
    finished[i]=marks[i].every(Boolean)?[d.getFullYear(),d.getMonth()+1,d.getDate()].map(n=>String(n).padStart(2,'0')).join('-'):'';
    $('os-safe-'+i).textContent=checkedAt(i);
});
actions.set('reset-checks',()=>{
    if (marks.some(row=>row.some(Boolean))&&!window.confirm('보호 점검 표시를 모두 지울까요?')) return;
    finished.fill(''); marks.forEach(row=>row.fill(false));protection();
});
function protectionButton(c) {
    return c.grade!=='상태 보류'&&['breach','privacy','guide'].includes(c.code)?button('보호 점검표','tab','protection'):'';
}
blocks.push(protectionButton);
deskTools.push(()=>['J61','J62','J63'].includes(exercise)?button('보호 점검표','tab','protection'):'');
