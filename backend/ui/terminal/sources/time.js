// Explicit offsets preserve the supplied meaning across daylight-saving changes.
function utcMoment(text,offset) {
    if (!/^[1-9]\d{3}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(text) || !/^[+-]\d{2}:\d{2}$/.test(offset))
        throw Error('두 날짜와 시차를 확인하세요. 예를 들어 한국은 +09:00, UTC는 +00:00입니다.');
    const t=Date.parse(text+':00Z'), minutes=Number(offset.slice(1,3))*60+Number(offset.slice(4));
    if (!Number.isFinite(t)||new Date(t).toISOString().slice(0,16)!==text||Number(offset.slice(4))>=60||minutes>840)
        throw Error('날짜·시각과 UTC 시차를 확인하세요. 가능한 시차는 ±14시간 이내입니다.');
    const utc=t-(offset[0]==='-'?-1:1)*minutes*60000;
    if(new Date(utc).getUTCFullYear()>9999) throw Error('UTC 변환 범위를 넘어갑니다.');
    return utc;
}
function lagTime(a,b) {
    const minutes=Math.round((b-a)/60000), n=Math.abs(minutes);
    return {minutes,label:minutes===0?'두 시각이 같습니다.':
        `두 번째가 ${Math.floor(n/1440)}일 ${Math.floor(n/60)%24}시간 ${n%60}분 ${minutes<0?'이름':'늦음'}`};
}
function timeForm(box) {
    box.innerHTML=`<h3>관측·발표·정정 시각 차이</h3>
        <p>두 사건의 현지 시각과 그 날짜의 UTC 시차를 입력하세요. 일광절약시간은 직접 반영해야 합니다.</p>
        <form>${['기준 시각','비교 시각'].map((key,i)=>`<div class="os-toolbar os-gap">
            <label class="os-query">${key}<input id="os-time-${i}" type="datetime-local" min="1000-01-01T00:00" max="9999-12-31T23:59" required></label>
            <label>UTC 시차<input id="os-zone-${i}" type="text" value="+00:00" required maxlength="6" autocomplete="off"></label>
            <button type="button" data-utc="${i}">UTC</button>
            <button type="button" data-kst="${i}">한국</button>
        </div>`).join('')}<button type="submit" class="os-primary">시차 반영해 계산</button></form>
        <div class="os-tip os-gap" id="os-lag" role="status">예시 시차 · 한국 +09:00 / 인도 +05:30 / 뉴욕 -05:00 또는 -04:00</div>`;
    const form=box.querySelector('form'), dest=$('os-lag');
    const format=n=>new Date(n).toISOString().slice(0,16).replace('T',' ')+' UTC';
    form.oninput=()=>dest.replaceChildren();
    form.onclick=e=>{
        const key=e.target.dataset.utc??e.target.dataset.kst;
        if(key!==undefined) {
            $('os-zone-'+key).value=e.target.hasAttribute('data-kst')?'+09:00':'+00:00';
            dest.replaceChildren();
        }
    };
    form.onsubmit=e=>{
        e.preventDefault();
        try {
            const [a,b]=[0,1].map(i=>utcMoment($('os-time-'+i).value,$('os-zone-'+i).value.trim()));
            const diff=lagTime(a,b);
            dest.innerHTML=`<b>${esc(diff.label)} · ${diff.minutes.toLocaleString()}분</b>
                <p>${esc(format(a))} → ${esc(format(b))}</p><small>두 시점의 경과 시간입니다. 영업일 수와 실제 지연 원인은 따로 확인하세요.</small>`;
        } catch(err){dest.textContent=err.message;}
    };
}
localTools.set('time',{name:'시각 차이',mount:timeForm,supports:[
    'media','fact','broadcast','brief','flight','map','weather','wind','sat','fire','incident','notice',
    'transport','port','logis','street','press','gaz','rss','social','ads','trend','market','chain']});
