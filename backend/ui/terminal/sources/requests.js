const endpoint='/api/mkt/osint/';
let services=[];
async function serviceList() {
    try { services=(await getJSON(endpoint+'services')).services; }
    catch { services=[]; }
}
async function request(path, payload) {
    if (usingSnapshot) throw new Error('서버 재시작 후 다시 연결하세요.');
    let res, body;
    try {
        res = await fetch(endpoint+path, {method:'POST', cache:'no-store', credentials:'same-origin',
            headers:{'Content-Type':'application/json','X-AISiLa-Source':'1'}, body:JSON.stringify(payload)});
        if (res.status===401) location.href='/login';
        body = await res.json();
    } catch {
        throw new Error('터미널에 연결하지 못했습니다. 로그인 상태와 연결을 확인하세요.');
    }
    if (!res.ok) throw new Error(body.message || '요청을 완료할 수 없습니다.');
    return body;
}
const byService = name => services.find(s=>s.name===name);
const forCard = c => services.filter(s=>s.card===c.id || s.card===c.peer || s.aliases?.includes(c.id));
const resultTools=[], recordTools=[], formTools=[];
let lastRead, activeService='', readBusy=false, readerError='', serial=0;
function selectedService() {
    return byService(activeService)||byService('gazette')||services[0];
}
function sameRead(s) { return lastRead && lastRead.service === s.name; }
function switchTo(name) {
    if (!byService(name)) return;
    if (readBusy) {
        ++serial;
        readBusy=false;
        notice('이전 응답은 표시하지 않습니다. 이미 보낸 요청과 보관은 계속될 수 있습니다.');
    }
    activeService=name;
    readerError='';
    show('lookup');
}
sections.push(c => {
    const actions = forCard(c).map(s=>button(s.label+(s.ready?' 조회':' 이용 조건'),'reader',s.name,s.ready?'os-primary':''));
    return actions.length ? '<div class="os-actions os-gap">'+actions.join('')+'</div>' : '';
});
actions.set('reader',switchTo);
actions.set('reload-services',async()=>{
    await serviceList();
    if (view==='lookup') renderLookup();
});
