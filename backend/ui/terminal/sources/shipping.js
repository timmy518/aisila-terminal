// A schedule difference does not require a shipment number. No persistence or network.
const dayGap=(a,b)=>Math.round((Date.parse(b+'T00:00:00Z')-Date.parse(a+'T00:00:00Z'))/86400000);
sections.push(c=>{
    if (c.id!=='C48-19') return '';
    return `<section class="os-box os-gap">
        <h3>선사 일정 대조 · 권한이 있는 자사 화물에 한함</h3>
        <p>공식 포털에서 권한과 일정을 확인한 뒤 같은 항만·같은 현지 시간대의 예정일을 비교하세요.
        이 화면은 운송장·컨테이너·예약 번호를 받지 않습니다.</p>
        <div class="os-actions">${outbound('https://www.maersk.com/tracking','Maersk 공식 조회')}
        ${outbound('https://www.maersk.com/news/category/advisories','선사 공지')}</div>
        <form id="os-delivery" autocomplete="off">
            <div class="os-toolbar os-gap">
            <label>최초 예정일<input type="date" id="os-original-eta" required></label>
            <label>변경 예정일<input type="date" id="os-latest-eta" required></label>
            <button type="submit">일수 비교</button>${button('입력 지우기','clear-eta')}</div>
            <label class="os-actions"><input type="checkbox" required>두 날짜는 조회 권한이 있고 항만·시간대가 같습니다.</label>
            <output class="os-kicker" id="os-shift" aria-live="polite"></output>
            <p class="os-sub">창을 닫으면 날짜는 사라집니다. 입항 지연의 원인은 해당 공지에서 따로 확인하세요.</p>
        </form>
    </section>`;
});
root.addEventListener('submit',event=>{
    if(event.target.id!=='os-delivery') return;
    event.preventDefault();
    const n=dayGap($('os-original-eta').value,$('os-latest-eta').value);
    $('os-shift').textContent=Number.isFinite(n)?(n?Math.abs(n)+'일 '+(n>0?'늦어짐':'앞당겨짐'):'변동 없음'):'날짜를 확인하세요.';
});
root.addEventListener('input',event=>{
    if (event.target.closest('#os-delivery')) $('os-shift').textContent='';
});
const clearETA=()=>{
    if ($('os-delivery')) { $('os-delivery').reset(); $('os-shift').textContent=''; }
};
actions.set('clear-eta',clearETA);
modal.addEventListener('close',clearETA);
