function gettingStarted() {
    const ready=services.filter(s=>s.ready).length;
    const fixed=services.filter(s=>s.schedule).reduce((n,s)=>n+Object.keys(s.choices).length,0);
    return `<div class="os-box"><h3>공개자료 시작하기</h3>
        <div class="os-grid os-gap">
            <section class="os-box"><b>1 · 자료 찾기</b>
                <p>출처와 용도를 검색하세요. ‘제공처 이동’은 원문·기관, ‘주제별 대안’은 관련 참고처를 새 탭에서 엽니다.</p>
                <div class="os-actions">${button('출처 찾기','tab','library')}${button('두 출처 이상 비교','tab','compare')}</div></section>
            <section class="os-box"><b>2 · 같은 근거인지 확인</b>
                <p>서로 다른 출처의 발표일, 기준일과 식별자를 확인하세요. 같은 글을 전재한 매체는 한 근거로 봅니다.</p>
                <div class="os-actions">${button('사례 고르기','tab','cases')}${button('자료실','tab','desk')}</div></section>
            <section class="os-box"><b>3 · 조회와 보관 구분</b>
                <p>조회 전 제공처, 조사 범위, 비용과 보관 여부를 확인하세요. 기관별 실제 응답과 이용 권리는 달라질 수 있습니다.</p>
                <div class="os-actions">${button('직접 조회','tab','lookup')}${button('서버 보관소','tab','history')}</div></section>
        </div>
        <details class="os-box os-gap"><summary>데이터가 남는 위치와 지우는 방법</summary>
            <dl>${pair('이 화면','검색과 문서·표는 브라우저에서 처리합니다. 해당 도구나 화면을 바꾸면 문서·표 입력이 지워집니다.')}
            ${pair('현재 창','자료실·사례 확인표·보호 점검은 새로고침으로 지워집니다. 직접 내려받은 파일은 별도로 지우세요.')}
            ${pair('이 브라우저','즐겨찾기에는 출처 번호만 저장됩니다. 랩에 보낸 수치는 랩에서 삭제하세요. 공용 기기 사용에 주의하세요.')}
            ${pair('이 서버','관보·지정 통계의 조회 결과와 사용자가 켠 갱신 설정은 서버에 보관되어 로그인 사용자끼리 공유합니다. 보관본은 정기 갱신을 중지한 뒤 보관소에서 삭제할 수 있습니다.')}
            ${pair('제공처','직접 조회와 정기 갱신은 제공처로 요청을 보냅니다. 해당 제공처의 로그·보관 정책이 적용됩니다. 원문 링크는 외부 사이트를 엽니다.')}</dl>
            <p>다른 사람의 신원·동선, 비공개 자료, 계정 목록, 구독 주소와 인증값은 입력하지 마세요.</p>
            <div class="os-actions">${button('보호 점검','tab','protection')}${button('문서·표','tab','local')}${button('정기 갱신','tab','plans')}</div></details>
        <details class="os-box os-gap"><summary>조회 준비 상태와 운영 설정 · ${ready} / ${services.length}</summary>
            <p>설정 충족은 제공처의 응답을 보장하지 않습니다. 이 목록을 열 때는 외부 서비스에 접속하지 않습니다.</p>
            <p>인증값은 운영자가 서버 보관함에 키 이름으로 등록합니다. 계약형은 AISILA_SOURCE_CONTRACTS에 허용할 서비스 코드만 쉼표로 구분해 등록하고 매번 비용을 확인해야 합니다.</p>
            <small>정기 갱신은 초기 상태에서 꺼져 있습니다. 활성화 가능한 고정 자료는 현재 ${fixed}개입니다.</small>
            ${!services.length?button('목록 다시 받기','tab','lookup'):readerCategories(services).map(([label,rows])=>`<h3 class="os-gap">${esc(label)}</h3>
                ${rows.map(s=>`<div class="os-box os-row os-gap"><div>${button(s.label,'reader',s.name)}
                    ${flag(s.ready?'설정 충족':!s.approved?'관리자 승인 필요':'인증값 필요')}
                    <p>${esc(s.hint)} · ${esc(s.credential||'키 불필요')}${s.contract?' · 계약 코드 '+esc(s.name):''}</p></div>
                    ${outbound(s.docs,'제공처 안내')}</div>`).join('')}`).join('')}</details>
        </div>`;
}
