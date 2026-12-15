// Longest common subsequence over complete lines. Bounded even for disjoint versions.
function reviewText(a,b,relax=false) {
    const lines=text=>{
        if (!text.trim() || text.length>60000) throw Error('각 문서를 1~60,000자로 입력하세요.');
        const parts=text.replace(/\r\n?/g,'\n').split('\n');
        if (parts.length>500) throw Error('문서당 500줄까지 대조할 수 있습니다.');
        return parts;
    };
    const left=lines(a), right=lines(b);
    const norm=line=>relax?line.trim().replace(/\s+/g,' '):line;
    const x=left.map(norm),y=right.map(norm), m=x.length,n=y.length;
    const dp=Array.from({length:m+1},()=>new Uint16Array(n+1));
    for (let i=m-1;i>=0;i--) for(let j=n-1;j>=0;j--)
        dp[i][j]=x[i]===y[j]?1+dp[i+1][j+1]:Math.max(dp[i+1][j],dp[i][j+1]);
    const changes=[];
    let i=0,j=0;
    while(i<m||j<n) {
        if (i<m && j<n && x[i]===y[j]) {i++;j++;}
        else if (j===n || i<m && dp[i+1][j]>=dp[i][j+1]) changes.push({side:'삭제',num:i+1,line:left[i++]});
        else changes.push({side:'추가',num:j+1,line:right[j++]});
    }
    const equal=dp[0][0];
    return {equal,added:n-equal,dropped:m-equal,changes};
}
function numericReview(a,b) {
    const counts=new Map();
    function count(text,increment) {
        for(const val of text.normalize('NFKC').match(/[+−-]?\d+(?:[.,]\d+)*%?/g)||[])
            counts.set(val,(counts.get(val)||0)+increment);
    }
    count(a,1); count(b,-1);
    return [...counts].filter(([,n])=>n!==0);
}
function countTerm(text,term) {
    const norm=s=>s.normalize('NFC').toLowerCase();
    return term.trim()?norm(text).split(norm(term.trim())).length-1:0;
}
