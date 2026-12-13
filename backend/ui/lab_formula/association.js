    const C4 = '관계';
    def('corr', '상관', C4, '피어슨 상관계수 (−1~1)', ['s:자료1', 's:자료2'], 'num', (a, b) => pearson(...pairs(a, b)));
    def('corrp', '상관유의확률', C4, '상관계수가 우연일 확률 (작을수록 유의)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); return corrP(pearson(x, y), x.length); });
    def('spearman', '스피어만', C4, '순위로 계산한 상관계수', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); return pearson(ranks(x), ranks(y)); });
    def('kendall', '켄달', C4, '켄달의 타우 (순서가 같은 쌍과 다른 쌍의 비율)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); if (x.length > 3000) throw new Error('켄달은 3,000쌍까지만 계산합니다 (구간을 좁히거나 주기를 바꾸세요)'); return kendall(x, y); });
    def('cov', '공분산', C4, '두 자료의 공분산', ['s:자료1', 's:자료2'], 'num', (a, b) => covar(...pairs(a, b)));
    def('pcorr', '편상관', C4, '셋째 자료의 영향을 뺀 상관계수', ['s:자료1', 's:자료2', 's:통제'], 'num', (a, b, c) => { const rab = pearson(...pairs(a, b)), rac = pearson(...pairs(a, c)), rbc = pearson(...pairs(b, c)); return (rab - rac * rbc) / Math.sqrt((1 - rac * rac) * (1 - rbc * rbc)); });
