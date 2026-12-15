function outbound(link, label) {
    if (!/^https:\/\/[a-z0-9.-]+\.[a-z]{2,}\/[a-zA-Z0-9_./-]*$/.test(link)) return '';
    return `<a href="${esc(link)}" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer">
        ${esc(label)} ↗ · ${esc(new URL(link).hostname)}</a>`;
}
sections.push(c => {
    const ref = data.links?.[c.id];
    if (!ref) return '<p>외부 연결 보류 중입니다. 카드의 이용 조건을 확인하세요.</p>';
    return `<div class="os-box os-gap os-destination">
        ${outbound(ref.url,ref.related?'관련 주제 자료':'서비스 · 운영기관')}
        <p>${ref.related?'이 카드의 원문 주소가 확인되지 않아 주제별 참고처를 연결했습니다. ':''}새 탭에서 직접 확인합니다. 검색어나 계정 정보는 전달하지 않습니다.</p></div>`;
});
