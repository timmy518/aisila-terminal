    const formatKRW = (num) => new Intl.NumberFormat('ko-KR', { maximumFractionDigits: 0 }).format(num);
    const formatUSD = (num) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(num);
