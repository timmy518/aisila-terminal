
    // 가격 문자열에서 끝의 0을 뺀 소수 자릿수. 한 화면 안에서는 가장 긴 것에 맞춘다
    const dvDp = (strs) => strs.reduce((dp, s) => Math.max(dp, (String(s).split('.')[1] || '').replace(/0+$/, '').length), 0);
    const dvPx = (v, dp) => Number(v).toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp });
    const dvUsd = (v) => v >= 1e9 ? `$${(v / 1e9).toFixed(2)}B` : v >= 1e6 ? `$${(v / 1e6).toFixed(2)}M` : v >= 1e4 ? `$${(v / 1e3).toFixed(1)}K` : `$${Math.round(v).toLocaleString('en-US')}`;
    const dvSz = (v) => v.toLocaleString('en-US', { maximumFractionDigits: v >= 100 ? 1 : 4 });
    const dvDpOf = (key) => Math.max((dvQuote[key] || {}).dp || 0, key === dvKey() && dvBook ? dvBook.dp : 0);
    function dvSetPx(key, px) {
        const q = dvQ(key);
        q.px = px;
        q.dp = Math.min(8, Math.max(q.dp || 0, dvDp([px]), px >= 10000 ? 0 : px >= 1 ? 2 : 4));  // 자릿수가 틱마다 바뀌어 숫자가 흔들리지 않게 가장 길었던 것을 기억
        return q;
    }
