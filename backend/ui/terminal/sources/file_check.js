function fileReview(box) {
    box.innerHTML=`<h3>본인 파일 · 두 판본의 지문과 공개 전 점검</h3>
        <p>SHA-256은 파일 전체를 비교합니다. 값이 같아도 내용의 진위나 공개 권한은 따로 확인해야 합니다.</p>
        <small>JPEG의 첫 스캔 전 헤더와 PNG의 대표 표시, PDF의 일부 속성 표지만 찾습니다. 다른 형식은 지문만 계산합니다.</small>
        <form><div class="os-toolbar os-gap">
        <label>기준 파일 · 최대 12 MiB<input type="file" id="os-file-base" required></label>
        <label>다른 판본 (선택)<input type="file" id="os-file-other"></label></div>
        <div class="os-toolbar"><label>발행처에서 별도로 확인한 SHA-256 (선택)
        <input id="os-issued" maxlength="64" pattern="[0-9a-fA-F]{64}" autocomplete="off"></label>
        <button type="submit" class="os-primary">파일 확인</button></div></form>
        <div id="os-fingerprint" role="status"></div>`;
    const form=box.querySelector('form'), dest=$('os-fingerprint');
    let seq=0;
    form.oninput=()=>{seq++;dest.replaceChildren();};
    form.onsubmit=async e=>{
        e.preventDefault();
        const id=++seq, hashes=[], cards=[];
        const expected=$('os-issued').value.trim().toLowerCase();
        dest.textContent='브라우저 안에서 확인 중…';
        try {
            const files=[$('os-file-base').files[0],$('os-file-other').files[0]].filter(Boolean);
            if(files.some(f=>!f.size||f.size>12*1024*1024)) throw Error();
            for (const f of files) {
                const buf=await f.arrayBuffer();
                if(!dest.isConnected||id!==seq) return;
                const summary=metadataFlags(buf), hash=await digestHex(buf,window.crypto?.subtle);
                if(!dest.isConnected||id!==seq) return;
                cards.push(`<div class="os-box"><h3>${cards.length?'비교':'기준'} · ${summary.type} · ${f.size.toLocaleString()} 바이트</h3>
                    <p>${hash?esc(hash):'SHA-256은 HTTPS 또는 로컬 보안 환경에서 지원합니다.'}</p>
                    <div class="os-actions">${summary.flags.map(flag).join('')||'점검 범위에서 찾은 표시 없음'}</div>
                    <small>${summary.complete?'대표 헤더만 확인':'일부만 확인했거나 형식 미지원'}</small></div>`);
                hashes.push(hash);
            }
            dest.innerHTML=`<div class="os-tip">${expected?'<p>발행처와 기준 파일 · '+identifyMatch(hashes[0],expected)+'</p>':''}
                ${hashes.length===2?'<p>두 파일 · '+identifyMatch(...hashes)+'</p>':''}
                얼굴·이름·문서 내용·위치 노출은 원본을 직접 검토하세요. 표시가 없어도 개인정보가 남아 있을 수 있습니다.</div>
                <div class="os-grid os-gap">${cards.join('')}</div>`;
        } catch { if(id===seq) dest.textContent='파일 크기와 읽기 권한을 확인하세요. 파일마다 1바이트~12 MiB까지입니다.'; }
    };
}
localTools.set('file',{name:'파일 지문·속성',mount:fileReview,supports:[
    'doc','archive','clean','format','privacy','verify','street','photo','paper','fact','brief','table','opensource']});
