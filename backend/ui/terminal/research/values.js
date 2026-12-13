
    // ---------------------------------------------------------------- 리서치 탭: 종목 하나의 시세·목표가·거래량·옵션·공매도·내부자·뉴스·공시를 한 화면에서

    const rsNormalize = (value) => {
        const sym = String(value).trim().toUpperCase();
        if (/^\d{6}-(KS|KQ)$/.test(sym)) return sym.replace('-', '.');
        return /^[A-Z]+\.[A-Z]$/.test(sym) ? sym.replace('.', '-') : sym;
    };
    const rsKorean = (sym) => /^\d{6}(?:\.(KS|KQ))?$/.test(sym);
    const rsMoney = (v, dp) => v == null ? '–' : rsKorean(rsSym) ? Number(v).toLocaleString('ko-KR') + '원' : usd(v, dp);
    const rsAmount = (v) => {
        if (v == null) return '–';
        if (!rsKorean(rsSym)) return '$' + big(v);
        const n = Math.abs(v);
        const unit = n >= 1e12 ? 1e12 : n >= 1e8 ? 1e8 : 1;
        return (v / unit).toLocaleString('ko-KR', { maximumFractionDigits: 2 }) + (unit === 1e12 ? '조 원' : unit === 1e8 ? '억 원' : '원');
    };
