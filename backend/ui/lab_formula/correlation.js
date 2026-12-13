    def('corrmat', '상관행렬', C4, '여러 자료 사이의 상관계수 표', ['s*:자료들'], 'table', (...list) => table([''].concat(list.map((s, i) => s.name || `자료${i + 1}`)), list.map((a, i) => [a.name || `자료${i + 1}`].concat(list.map((b) => pearson(...pairs(a, b))))), '상관 행렬'));
    def('dist', '거리', C4, '표준화한 두 곡선 사이의 평균 거리 (작을수록 닮았다)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const [x, y] = pairs(a, b), zx = zs(x), zy = zs(y); return Math.sqrt(mean(zx.map((v, i) => (v - zy[i]) ** 2))); });
    def('dtw', 'DTW거리', C4, '시간을 늘이고 줄여 맞춘 두 곡선의 거리 (표준화 후, 한 칸당. 작을수록 닮았다)', ['s:자료1', 's:자료2'], 'num', (a, b) => { const x = zs(vals(a)), y = zs(vals(b)); if (x.length * y.length > 4e6) throw new Error('DTW는 자료가 너무 길면 계산하지 않습니다 (구간을 좁히세요)'); return dtw(x, y) / (x.length + y.length); });

