// Check container flags only. No field values, names, coordinates, or document contents leave this function.
function metadataFlags(buffer) {
    const a=new Uint8Array(buffer), v=new DataView(buffer);
    const seen=new Set(), n=a.length;
    const output=(type,complete,width,height)=>({type,complete,flags:[...seen],width,height});
    const sig=(i,s)=>i+s.length<=n && [...s].every((c,k)=>a[i+k]===c.charCodeAt(0));
    if(sig(0,'\xff\xd8\xff')) {
        let width,height,i=2;
        for(let part=0;part<4096 && i+4<=n;part++) {
            if(a[i++]!==255) break;
            while(i<n&&a[i]===255) i++;
            if(i+3>n) break;
            const marker=a[i++], len=v.getUint16(i);
            if (len<2||i+len>n) break;
            if (marker===0xda) return output('JPEG',!!width&&!!height,width,height);
            if (marker===0xe1) seen.add(len>=8&&sig(i+2,'Exif\0\0')?'EXIF':'APP1 · XMP 등');
            if (marker===0xed) seen.add('APP13 · IPTC 등');
            if (marker===0xfe) seen.add('주석');
            if (marker>=0xc0&&marker<=0xcf&&![0xc4,0xc8,0xcc].includes(marker)&&len>=8) {
                height=v.getUint16(i+3);width=v.getUint16(i+5);
            }
            i+=len;
        }
        return output('JPEG',false);
    }
    if (sig(0,'\x89PNG\r\n\x1a\n')) {
        let i=8,width,height;
        for(let part=0;part<4096&&i+12<=n;part++) {
            const len=v.getUint32(i), tag=String.fromCharCode(...a.subarray(i+4,i+8));
            if(i+12+len>n) break;
            if(part===0) {
                if(tag!=='IHDR'||len!==13) break;
                width=v.getUint32(i+8);height=v.getUint32(i+12);
            }
            if(tag==='eXIf') seen.add('EXIF');
            if(['tEXt','zTXt','iTXt'].includes(tag)) seen.add('텍스트 · '+tag);
            if(tag==='tIME') seen.add('수정 시각');
            if(tag==='acTL') seen.add('애니메이션');
            i+=12+len;
            if(tag==='IEND') return output('PNG',i===n&&!!width&&!!height,width,height);
        }
        return output('PNG',false);
    }
    if (sig(0,'%PDF-')) {
        const chunks=new TextDecoder('latin1').decode(a);
        if (/\/Metadata\b|<x:xmpmeta\b/.test(chunks)) seen.add('메타데이터 표시');
        if (/\/(?:Title|Author|Creator|Producer|ModDate|CreationDate|Info)\b/.test(chunks)) seen.add('문서 속성 표시');
        return output('PDF',false);
    }
    return output('기타 파일',false);
}
async function digestHex(array,subtle) {
    if(!subtle) return '';
    const hash=await subtle.digest('SHA-256',array);
    return [...new Uint8Array(hash)].map(x=>x.toString(16).padStart(2,'0')).join('');
}
function identifyMatch(a,b) {
    if (!a||!b) return '비교할 수 없음';
    return a===b?'SHA-256 일치':'SHA-256 불일치';
}
