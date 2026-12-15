// Parse inert, bounded public tables. Only requested dates and numbers can reach a series.
function readTable(input, delimiter) {
    if (input.length>262144||!['\t',',',';'].includes(delimiter)||/[\0\u202a-\u202e\u2066-\u2069]/.test(input))
        throw Error('구분 기호, 문자 또는 표 크기를 확인하세요. 최대 256 KiB입니다.');
    const rows=[];
    let cell='', row=[], quoted=false, closed=false;
    const text=input.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n');
    function finish() {
        if (row.length>=32 || cell.length>2048) throw Error('최대 32열, 셀당 2,048자까지 지원합니다.');
        row.push(cell.trim());
        cell=''; closed=false;
    }
    for (let i=0;i<=text.length;i++) {
        const ch=i<text.length?text[i]:'\n';
        if (quoted) {
            if(ch!=='"') cell+=ch;
            else if(text[i+1]==='"') {cell+='"';i++;}
            else {quoted=false;closed=true;}
        } else if (ch===delimiter || ch==='\n') {
            finish();
            if(ch!=='\n') continue;
            if (row.some(Boolean)) {
                if (rows.length && row.length!==rows[0].length) throw Error((rows.length+1)+'번째 행의 열 수가 다릅니다.');
                if(rows.length>=2001) throw Error('표는 제목을 빼고 2,000행까지 지원합니다.');
                rows.push(row);
            }
            row=[];
        } else if (!cell && !closed && ch==='"') quoted=true;
        else if (ch==='"' || closed) throw Error('따옴표 구분을 확인하세요.');
        else cell+=ch;
    }
    if (quoted) throw Error('닫히지 않은 따옴표가 있습니다.');
    if (rows.length<2 || rows[0].length<2) throw Error('제목 행과 2개 이상의 열, 수치 행이 필요합니다.');
    const header=rows.shift();
    if (header.some(h=>!h||h.length>80)||new Set(header).size!==header.length)
        throw Error('제목은 빈칸이나 중복 없이 열마다 80자 이내로 지정하세요.');
    return {header,rows};
}
function tableDate(raw,freq) {
    if (freq==='Y' && /^\d{4}$/.test(raw)) raw+='-01-01';
    if (freq==='M' && /^\d{4}-\d{2}$/.test(raw)) raw+='-01';
    if (freq==='Q' && /^\d{4}[- ]?Q[1-4]$/i.test(raw)) raw=raw.slice(0,4)+'-'+String(Number(raw.at(-1))*3-2).padStart(2,'0')+'-01';
    if(!/^[1-9]\d{3}-\d{2}-\d{2}$/.test(raw)) return '';
    const value=Date.parse(raw+'T00:00:00Z');
    return Number.isFinite(value)&&new Date(value).toISOString().slice(0,10)===raw?raw:'';
}
function tableNumber(raw) {
    if (/^(?:|N\/?A|null|\.\.|—|-)$/i.test(raw)) return null;
    if (!/^[+-]?(?:(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d*)?|\.\d+)(?:e[+-]?\d{1,3})?$/i.test(raw))
        return NaN;
    const n=Number(raw.replaceAll(',',''));
    if (!Number.isFinite(n) || Math.abs(n)>Number.MAX_SAFE_INTEGER || n===0&&/[1-9]/.test(raw.split(/[eE]/)[0])) return NaN;
    return n;
}
function measureTable(parsed,dateCol,valueCol,freq) {
    if (dateCol===valueCol || !parsed.header[dateCol] || !parsed.header[valueCol]) throw Error('서로 다른 두 열을 선택하세요.');
    const used=new Set();
    const rows=parsed.rows.map((row,i)=>{
        const when=tableDate(row[dateCol],freq);
        const number=tableNumber(row[valueCol]);
        if (!when || Number.isNaN(number)) throw Error((i+2)+'번째 행의 날짜 또는 수치를 확인하세요. 수식은 사용할 수 없습니다.');
        const period=({D:when,W:Math.floor((Date.parse(when)/86400000+3)/7),M:when.slice(0,7),
            Q:when.slice(0,4)+'Q'+Math.ceil(+when.slice(5,7)/3),Y:when.slice(0,4)})[freq];
        if (period==null || used.has(period)) throw Error(when+'의 주기가 겹칩니다. 확인 후 한 기간에 하나의 값만 넣어주세요.');
        used.add(period);
        return {date:when,value:number,fields:{'관측값':number==null?'결측':String(number)}};
    }).sort((a,b)=>b.date.localeCompare(a.date));
    const numbers=rows.map(r=>r.value).filter(Number.isFinite);
    if (!numbers.length) throw Error('수치가 하나 이상 필요합니다.');
    const sum=numbers.reduce((acc,v)=>acc+v,0);
    return {rows,valid:numbers.length,sum,mean:sum/numbers.length};
}
