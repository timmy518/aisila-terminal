function protection() {
    main.innerHTML = `<section class="os-box">
        <h3>공개 정보와 개인 보호</h3>
        <p class="os-gap">제3자의 계정과 동선을 연결하거나 유출된 원문을 가져오지 않습니다.
            본인 확인과 피해 예방은 아래 공식 안내에서 진행하세요. 계정과 비밀번호를 이 화면에 입력하지 마세요.</p>
        <div class="os-actions">
        <a href="https://www.kisa.or.kr/118" target="_blank" rel="noopener noreferrer">한국인터넷진흥원 안내 ↗</a>
        <a href="https://www.privacy.go.kr/" target="_blank" rel="noopener noreferrer">개인정보 포털 ↗</a>
        ${button('사고 대응 사례','scenario','J62')}${button('공개 전 검토','scenario','J61')}</div>
        <small>검토한 1,617행 중 555행은 출처 카드, 1,062행은 아래의 보호 대안으로 분류했습니다. 숫자는 실제 피해 및 유출 건수가 아닙니다.</small>
        </section>${safetyPanel()}<div class="os-grid os-gap">${data.safeguards.map(x=>`<article class="os-card">
        <span class="os-kicker">${esc(x.title)} · ${x.count}행</span><b>${esc(x.alternative)}</b>
        <p>${esc(x.first)} / ${esc(x.second)}</p><small>${esc(x.limit)}</small></article>`).join('')}</div>`;
}
function guides(){
    const groups = unique(data.guides.map(x=>x.group));
    main.innerHTML = `${gettingStarted()}<div class="os-tip os-gap">공개 재구성본과 별도 OSINT4ALL.com 도구 목록에서 활용 주제를 정리했습니다. 실제 호환성이나 이용 허가가 보장되지는 않습니다.
        원본의 최신 내용은 달라질 수 있습니다. 아래는 편집 자료 75개를 주제별로 다시 정리한 제안입니다.</div>
        ${groups.map(g=>`<details class="os-box os-gap"><summary>${esc(g)} · ${data.guides.filter(v=>v.group===g).length}개</summary>
        <div class="os-grid os-gap">${data.guides.filter(x=>x.group===g).map(x=>`<article class="os-card">
        <b>${esc(x.title)}</b><p>${esc(x.a)} / ${esc(x.b)}</p>
        <small>${esc(x.guard)}</small>${x.screen === '대안 검토' ? button('보호 범위','tab','protection') : ''}
        </article>`).join('')}</div></details>`).join('')}`;
}
views.set('guide',{label:()=>'이용 안내',render:guides});
views.set('protection',{label:()=>'보호 점검',render:protection});
