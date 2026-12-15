function coverTool(box) {
    box.innerHTML=`<h3>본인 사진의 공개용 사본</h3>
        <p>사진 속 이름, 얼굴, 번호, 문서 등 가릴 곳을 넉넉하게 덮으세요. 원본을 유지하고 흰 배경에 새 PNG로 저장합니다.</p>
        <div class="os-toolbar os-gap"><label>정지 JPEG·PNG · 12 MiB · 최대 1,200만 화소 · 가로·세로 각 8,192px 이내
        <input type="file" accept="image/jpeg,image/png" id="os-photo"></label></div>
        <div id="os-preview"></div>`;
    const input=$('os-photo'), panel=$('os-preview');
    let task=0, current;
    const release=()=>{current?.close();current=null;};
    box.dispose=release;
    input.onchange=async()=>{
        release();
        const run=++task, f=input.files[0];
        panel.replaceChildren();
        if(!f) return;
        try {
            if(f.size>12*1024*1024||!f.size) throw Error();
            const raw=await f.arrayBuffer();
            if(!panel.isConnected||run!==task) return;
            const meta=metadataFlags(raw);
            if(!canCover(meta)) throw Error();
            const img=await createImageBitmap(new Blob([raw],{type:meta.type==='PNG'?'image/png':'image/jpeg'}));
            if (!panel.isConnected||run!==task) {img.close();return;}
            current=img;
            if(!canCover({...meta,width:img.width,height:img.height})) throw Error();
            panel.innerHTML=`<p>영역을 드래그하거나 아래에 복사본 좌표를 입력하세요. 자동 인식은 하지 않습니다.</p>
                <canvas aria-label="선택한 사진과 가린 영역 미리보기"></canvas>
                <form class="os-toolbar">${['왼쪽 X','위 Y','폭','높이'].map((k,i)=>`<label>${k} (px)
                <input required type="number" min="${i<2?0:1}" max="8192" step="1"></label>`).join('')}
                <button type="submit">영역 덮기</button></form>
                <div role="status" class="os-tip"></div>
                <div class="os-actions"><button type="button" data-undo>마지막 영역 취소</button>
                <label><input type="checkbox"> 사진 전체와 가린 영역을 검토했습니다.</label>
                <button type="button" class="os-primary" data-output disabled>새 PNG 저장</button></div>`;
            paintCopy(panel,current);
        } catch {
            if (run!==task) return;
            release();panel.textContent='이미지를 열지 못했습니다. 지원되는 정지 사진의 파일 형식과 크기를 확인하세요.';
        }
    };
}
localTools.set('cover',{name:'사진 가리기',mount:coverTool,supports:['privacy','photo','clean','verify','format']});
