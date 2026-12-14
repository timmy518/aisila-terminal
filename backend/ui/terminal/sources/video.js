nextLookups.push({match:(r,result)=>result.service==='youtube'&&!!r.channelId,
    label:'채널 ID 대조 준비',target:'channel',extract:r=>r.channelId});
formTools.push(s=>['youtube','channel'].includes(s.name)?
    `<div class="os-box os-gap"><b>YouTube Data API</b>
        <p>조회 시 서버가 ID를 YouTube에 보냅니다. 공개 메타데이터는 현재 창에만 표시하며 영상·댓글·계정 권한은 요청하지 않습니다.
        이용 시 YouTube 서비스 약관과 Google 개인정보처리방침이 적용됩니다.</p>
        <div class="os-actions">${outbound('https://www.youtube.com/t/terms','YouTube 약관')}
            ${outbound('https://policies.google.com/privacy','Google 개인정보처리방침')}</div></div>` : '');
