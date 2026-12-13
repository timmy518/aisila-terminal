"""조위 이차식 예측."""

def quad_pred(xs, ys, xq):
    sx = [sum(x ** k for x in xs) for k in range(5)]; sy = [sum((x ** k) * y for x, y in zip(xs, ys)) for k in range(3)]
    M = [[sx[i + j] for j in range(3)] + [sy[i]] for i in range(3)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        for r in range(3):
            if r != c: f = M[r][c] / M[c][c]; M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    a = [M[i][3] / M[i][i] for i in range(3)]
    return [a[0] + a[1] * x + a[2] * x * x for x in xq]
