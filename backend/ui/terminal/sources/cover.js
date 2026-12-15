// Draw an opaque pixel cover and export a *new* PNG. No source byte stream is copied.
function coverBounds(a,b,width,height) {
    const x=Math.max(0,Math.floor(Math.min(a.x,b.x))), y=Math.max(0,Math.floor(Math.min(a.y,b.y)));
    const x2=Math.min(width,Math.ceil(Math.max(a.x,b.x))), y2=Math.min(height,Math.ceil(Math.max(a.y,b.y)));
    if (![x,x2,y,y2].every(Number.isFinite)||x2<=x||y2<=y) return null;
    return [x,y,x2-x,y2-y];
}
function canCover(meta) {
    return meta.complete && ['JPEG','PNG'].includes(meta.type) && !meta.flags.includes('애니메이션') &&
        meta.width<=8192 && meta.height<=8192 && meta.width*meta.height<=12000000;
}
function paintCopy(container,original) {
    const canvas=container.querySelector('canvas');
    const status=container.querySelector('[role=status]');
    const done=container.querySelector('[data-output]');
    const undo=container.querySelector('[data-undo]');
    const check=container.querySelector('input[type=checkbox]');
    canvas.width=original.width; canvas.height=original.height;
    const c=canvas.getContext('2d',{alpha:false});
    const covers=[];
    let start=null, revision=0;
    function draw(preview) {
        c.fillStyle='#fff';c.fillRect(0,0,canvas.width,canvas.height);
        c.drawImage(original,0,0);
        c.fillStyle='#111';
        for(const area of covers) c.fillRect(...area);
        if (preview) c.fillRect(...preview);
    }
    function refresh() {
        draw();revision++;
        check.checked=false; done.disabled=true; undo.disabled=!covers.length;
        status.textContent=canvas.width+' × '+canvas.height+' px · 가린 영역 '+covers.length+'개';
    }
    function commit(a,b) {
        const rect=coverBounds(a,b,canvas.width,canvas.height);
        if (rect&&covers.length<80) covers.push(rect);
        refresh();
        if (!rect) status.textContent='그림 안의 영역을 선택하세요.';
        if (covers.length>=80) status.textContent='최대 80개 영역입니다.';
    }
    function point(event) {
        const r=canvas.getBoundingClientRect();
        return {x:(event.clientX-r.left)*canvas.width/r.width,y:(event.clientY-r.top)*canvas.height/r.height};
    }
    canvas.onpointerdown=e=>{
        if(e.button!==0||start) return;
        canvas.setPointerCapture(e.pointerId);
        start={...point(e),id:e.pointerId};
        check.checked=false;done.disabled=true;revision++;
    };
    canvas.onpointermove=e=>{if(start?.id===e.pointerId)draw(coverBounds(start,point(e),canvas.width,canvas.height));};
    canvas.onpointerup=e=>{
        if (start?.id!==e.pointerId) return;
        commit(start,point(e));start=null;
    };
    canvas.onlostpointercapture=canvas.onpointercancel=e=>{if(start?.id===e.pointerId){start=null;refresh();}};
    undo.onclick=()=>{covers.pop();refresh();};
    container.querySelector('form').onsubmit=e=>{
        e.preventDefault();
        const [x,y,w,h]=[...e.target.querySelectorAll('input')].map(el=>el.valueAsNumber);
        commit({x,y},{x:x+w,y:y+h});
    };
    check.onchange=()=>{done.disabled=!check.checked;revision++;};
    done.onclick=()=>{
        if(!check.checked||start) return;
        const ticket=++revision;
        done.disabled=true;
        canvas.toBlob(async blob=>{
            try {
                if(!blob||blob.type!=='image/png') throw Error();
                const info=metadataFlags(await blob.arrayBuffer());
                if(!info.complete||info.flags.length||info.type!=='PNG') throw Error();
                if(!canvas.isConnected||ticket!==revision||!check.checked) return;
                saveFile(blob,'aisila-reviewed.png');
                status.textContent='새 PNG를 내려받았습니다. 배포하기 전에 복사본을 다시 열어 검토하세요.';
            } catch { if(ticket===revision) status.textContent='복사본의 대표 속성을 확인하지 못해 저장을 중단했습니다.'; }
            finally {if(ticket===revision) done.disabled=false;}
        },'image/png');
    };
    refresh();
}
