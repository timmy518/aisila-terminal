    const C4 = '관계';
    def('corr', '상관', C4, '피어슨 상관계수 (−1~1)', ['s:자료1', 's:자료2'], 'num', (a, b) => pearson(...pairs(a, b)));
    def('corrp', '상관유의확률', C4, '상관계수가 우연일 확률 (작을수록 유의)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); return corrP(pearson(x, y), x.length); });
    def('spearman', '스피어만', C4, '순위로 계산한 상관계수', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); return pearson(ranks(x), ranks(y)); });
    def('kendall', '켄달', C4, '켄달의 타우 (순서가 같은 쌍과 다른 쌍의 비율)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b); if (x.length > 3000) throw new Error('켄달은 3,000쌍까지만 계산합니다 (구간을 좁히거나 주기를 바꾸세요)'); return kendall(x, y); });
    def('cov', '공분산', C4, '두 자료의 공분산', ['s:자료1', 's:자료2'], 'num', (a, b) => covar(...pairs(a, b)));
    def('pcorr', '편상관', C4, '셋째 자료의 영향을 뺀 상관계수', ['s:자료1', 's:자료2', 's:통제'], 'num', (a, b, c) => { const rab = pearson(...pairs(a, b)), rac = pearson(...pairs(a, c)), rbc = pearson(...pairs(b, c)); return (rab - rac * rbc) / Math.sqrt((1 - rac * rac) * (1 - rbc * rbc)); });
    def('ccf', '시차상관', C4, '시차를 바꿔 가며 낸 상관계수 표. 시차가 +면 둘째 자료가 그만큼 앞선다', ['s:자료1', 's:자료2', 'n:최대시차=12'], 'table', (a, b, n) => table(['시차', '상관계수', '쌍의 수'], ccfRows(a, b, Math.round(n)), '시차별 상관'));
    def('bestlag', '최적시차', C4, '상관계수가 가장 큰 시차 (+면 둘째 자료가 앞선다)', ['s:자료1', 's:자료2', 'n:최대시차=12'], 'num', (a, b, n) => ccfRows(a, b, Math.round(n)).filter((r) => ok(r[1])).sort((p, q) => q[1] - p[1])[0][0]);
    def('acf', '자기상관', C4, '자기 자신의 과거 값과의 상관계수 표', ['s:자료', 'n:최대시차=12'], 'table', (s, n) => { const a = vals(s); return table(['시차', '자기상관'], Array.from({ length: Math.round(n) }, (_, k) => [k + 1, pearson(a.slice(k + 1), a.slice(0, a.length - k - 1))]), '자기상관'); });
    def('corrmat', '상관행렬', C4, '여러 자료 사이의 상관계수 표', ['s*:자료들'], 'table', (...list) => table([''].concat(list.map((s, i) => s.name || `자료${i + 1}`)), list.map((a, i) => [a.name || `자료${i + 1}`].concat(list.map((b) => pearson(...pairs(a, b))))), '상관 행렬'));
    def('dist', '거리', C4, '표준화한 두 곡선 사이의 평균 거리 (작을수록 닮았다)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b), zx = zs(x), zy = zs(y); return Math.sqrt(mean(zx.map((v, i) => (v - zy[i]) ** 2))); });
    def('dtw', 'DTW거리', C4, '시간을 늘이고 줄여 맞춘 두 곡선의 거리 (표준화 후, 한 칸당. 작을수록 닮았다)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const x = zs(vals(a)), y = zs(vals(b)); if (x.length * y.length > 4e6) throw new Error('DTW는 자료가 너무 길면 계산하지 않습니다 (구간을 좁히세요)'); return dtw(x, y) / (x.length + y.length); });

