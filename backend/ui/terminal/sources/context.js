// Keep the original panes at full width until the reader requests inline links.
const entriesKey = 'aisila.publicSources.inline.v1';
const entriesToggle = $('os-entries');
function showEntries(enabled) {
    entriesToggle.checked = enabled;
    $('pages').classList.toggle('os-inline', enabled);
}
showEntries(store.get(entriesKey, '0') === '1');
entriesToggle.addEventListener('change', () => {
    showEntries(entriesToggle.checked);
    store.set(entriesKey, entriesToggle.checked ? '1' : '0');
});
window.addEventListener('storage', event => {
    if (event.key === entriesKey || event.key === null) showEntries(store.get(entriesKey, '0') === '1');
});

const pageLabels = {news:'뉴스',social:'소셜·OSINT',research:'리서치',lab:'랩',atlas:'관제'};
const originPage = name => name==='social' ? 'news' : name;
let context;
function jump(name) {
    if (modal.open) modal.close();
    if (name==='social' || name==='news') {
        const tab = document.querySelector('#nw-views [data-v="'+name+'"]');
        if (tab && !tab.classList.contains('on')) tab.click();
    }
    showPage(PAGES.findIndex(p=>p.id===originPage(name)));
}
async function relate(origin,text='') {
    const request = context = {origin,title:text.trim().slice(0,180),ids:suggestions(origin,text)};
    jump('osint');
    await open();
    if (!data || request!==context || !onPage('osint')) return;
    show('related');
}
function related() {
    if (!context) {
        main.innerHTML = `<div class="os-box"><h3>출발 화면 선택</h3>
           <p>기사 옆의 ‘검증’이나 리서치·관제·랩의 ‘공개자료’를 누르면 주제에 맞는 출처를 제안합니다.</p>
           <div class="os-actions">${Object.keys(pageLabels).map(k=>button(pageLabels[k],'topic',k)).join('')}</div></div>`;
        return;
    }
    const {origin, title, ids} = context;
    main.innerHTML = `<div class="os-box"><div class="os-row"><strong>${esc(pageLabels[origin])}에서 이어 보기</strong>
        <div class="os-actions">${button('← '+pageLabels[origin],'native',origin)}${['news','social'].includes(origin)?button('보도 시점 대조','press'):''}${button('문맥 지우기','forget')}</div></div>
        ${title?`<h3>${esc(title)}</h3>`:''}<p>브라우저 안에서 고른 참고처입니다. 검색어를 전송하거나 사실 여부를 자동 판정하지 않습니다.</p></div>
        <div class="os-grid">${ids.map(k=>sources.get(k)).filter(Boolean).map(c=>`<article class="os-card">
        <div class="os-row">${flag(c.theme)} ${flag(c.grade)}</div>${button(c.name,'card',c.id,'os-link')}
        <p>${esc(c.a)}</p><small>${esc(c.guard)}</small>
        <div class="os-actions">${favButton(c.id)}${extras.map(fn=>fn(c)).join('')}</div>
        </article>`).join('')}</div>`;
}
views.set('related',{label:()=> '관련 자료',render:related});
actions.set('topic',name=>relate(name));
actions.set('native',jump);
actions.set('forget',()=>{ context=null; related(); });
const monitor = {
    'C60-15':'레이어에서 산불 관측 자료를 확인합니다.',
    'C60-23':'상단 기상 지도에서 Windy 항목을 직접 고릅니다.',
    'C60-35':'상단 기상 지구본에서 바람과 해류를 선택합니다.',
    'C60-11':'배경 지도 선택에서 지도 유형을 고릅니다.',
    'C48-01':'항만별 운항 현황은 선박 지도에서 확인합니다.',
    'C48-02':'항만별 운항 현황은 선박 지도에서 확인합니다.',
    'C51-13':'기존 관제 표시를 참고하고 기관의 최신 공식 발표도 확인합니다.'
};
sections.push(c=>{
    const k = monitor[c.id] ? c.id : c.peer;
    const target = monitor[k] ? 'atlas' : c.code==='social' ? 'social' :
        ['media','fact','brief','press'].includes(c.code) ? 'news' :
        ['series','table','catalog','viz'].includes(c.code) ? 'lab' :
        ['co','finance','coalt','fund','market'].includes(c.code) ? 'research' : '';
    if (!target) return '';
    return `<div class="os-actions os-gap">${button(pageLabels[target]+' 열기','native',target)}
        ${target==='news'?button('소셜·OSINT 열기','native','social'):''}
        <small>${esc(monitor[k]||'해당 화면에서 자료를 선택하세요.')}</small></div>`;
});
for (const origin of ['news','research','lab','atlas']) {
    $('page-'+origin).addEventListener('click', e=>{
        const key = e.target.closest('button[data-os-entry]');
        if (!key) return;
        if (origin==='news') {
            const title = key.parentElement.querySelector('.ttl');
            relate(nwView==='social' ? 'social' : 'news',title?.textContent||'');
        } else if (origin==='atlas') {
            relate(origin,[$('at-side-title')?.textContent,...document.querySelectorAll('#at-layers input:checked + span + span')]
                .map(v=>typeof v==='string'?v:v?.textContent).filter(Boolean).join(' · ').slice(0,150));
        } else relate(origin,origin==='research'?String(rsSym||''):'');
    });
}
