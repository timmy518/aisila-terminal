    const PLOT_ZOOM = new Map();  // zoom 이름 -> { sig(어떤 자료의 확대 상태인지), z(배율, 1 = 전체), left(옆으로 넘긴 위치) }
    function plotLayout(o, W0, H, n) {
        const right = o.series.some((s) => s.axis === 'r'), padL = 48, padR = right ? 50 : 10, padT = 14, padB = 18;
        const sig = `${n}|${o.xs[0]}|${o.xs[n - 1]}`;
        let zs = o.zoom ? PLOT_ZOOM.get(o.zoom) : null;
        if (o.zoom && (!zs || zs.sig !== sig)) PLOT_ZOOM.set(o.zoom, zs = { sig, z: 1, left: 0 });  // 범위나 만기를 바꾸면 처음(전체)부터
        const W = Math.max(W0, Math.ceil(padL + padR + n * (o.minStep || 0)), zs ? Math.round(padL + padR + (W0 - padL - padR) * zs.z) : 0), wide = W > W0, w = W - padL - padR, h = H - padT - padB;
        const step = w / n;
        // 확대해서 일부만 보일 때는 세로축을 지금 보이는 구간의 값에 맞춘다 (끝쪽 행사가를 확대하면 작은 값도 크게 보이게)
        const seen = zs && wide ? [Math.max(0, Math.min(n - 1, Math.floor(zs.left / step))), Math.max(0, Math.min(n - 1, Math.ceil((zs.left + W0 - padL - padR) / step) - 1))] : [0, n - 1];
        return {padL, padR, padT, sig, zs, W, wide, w, h, step, seen};
    }
