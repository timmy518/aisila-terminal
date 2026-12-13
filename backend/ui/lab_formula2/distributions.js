
    // ---------------------------------------------------------------- 분포 함수
    function gammainc(a, x) {  // 정규화 하부 불완전 감마 P(a, x)
        if (x <= 0) return 0;
        if (x < a + 1) { let ap = a, s = 1 / a, d = s; for (let n = 1; n < 500; n++) { ap += 1; d *= x / ap; s += d; if (Math.abs(d) < Math.abs(s) * 1e-14) break; } return s * Math.exp(-x + a * Math.log(x) - lgamma(a)); }
        let b = x + 1 - a, c = 1 / 1e-300, d = 1 / b, h = d;
        for (let i = 1; i < 500; i++) { const an = -i * (i - a); b += 2; d = an * d + b; if (Math.abs(d) < 1e-300) d = 1e-300; c = b + an / c; if (Math.abs(c) < 1e-300) c = 1e-300; d = 1 / d; const del = d * c; h *= del; if (Math.abs(del - 1) < 1e-14) break; }
        return 1 - Math.exp(-x + a * Math.log(x) - lgamma(a)) * h;
    }
    const chi2sf = (q, k) => 1 - gammainc(k / 2, q / 2);  // 카이제곱 분포의 윗꼬리 확률
    const fsf = (f, d1, d2) => (f > 0 ? betainc(d2 / (d2 + d1 * f), d2 / 2, d1 / 2) : 1);  // F 분포의 윗꼬리 확률
    const normsf = (z) => 0.5 * erfc(z / Math.SQRT2);
    function erfc(x) { const z = Math.abs(x), t = 1 / (1 + z / 2), r = t * Math.exp(-z * z - 1.26551223 + t * (1.00002368 + t * (0.37409196 + t * (0.09678418 + t * (-0.18628806 + t * (0.27886807 + t * (-1.13520398 + t * (1.48851587 + t * (-0.82215223 + t * 0.17087277))))))))); return x >= 0 ? r : 2 - r; }
    const verdict = (p) => (p < 0.01 ? '1%에서 유의' : p < 0.05 ? '5%에서 유의' : p < 0.1 ? '10%에서 유의' : '유의하지 않음');
