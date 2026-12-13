
    // finviz식 종목 지도: 섹터 > 업종 > 종목 순으로 면적(지수 내 비중)을 나눈다
    const mapEls = {};  // 지도 상자 -> Map(종목 -> 칸) — 틱이 오면 그 칸만 바로 고치려고 (10-27)
    function renderMap(box, big, rows = mapRows, kr = false) {  // rows·kr: 한국 지도(10-28)는 krRows 를 넘기고 칸에 종목명을 적는다
        const W = box.clientWidth, H = box.clientHeight;
        if (!W || !H) return;
        const cap = TF_CAP[sectorTf], parts = [];
        squarify(groupBy(rows, 'sector'), 0, 0, W, H).forEach((sec) => {
            const avg = sec.items.reduce((sum, r) => sum + r.w * (r[sectorTf] || 0), 0) / sec.v;
            const head = sec.w > 44 && sec.h > 40 ? (big ? 16 : 12) : 0;
            if (head) parts.push(`<div class="sec-head" data-sec="${esc(sec.name)}" style="left:${sec.x}px;top:${sec.y}px;width:${sec.w - 1}px;height:${head}px">${esc(sec.name)} <span class="${avg >= 0 ? 'up' : 'down'}">${signed(avg)}%</span></div>`);
            squarify(groupBy(sec.items, 'ind'), sec.x, sec.y + head, sec.w - 1, sec.h - head - 1).forEach((ind) => {
                const label = big && ind.w > 80 && ind.h > 46 ? 11 : 0;
                if (label) parts.push(`<div class="ind-head" style="left:${ind.x}px;top:${ind.y}px;width:${ind.w - 1}px;height:${label}px">${esc(ind.name)}</div>`);
                const stocks = ind.items.map((r) => ({ ...r, v: r.w })).sort((a, b) => b.v - a.v);
                squarify(stocks, ind.x, ind.y + label, ind.w, ind.h - label).forEach((t) => {
                    const pct = t[sectorTf], label = kr ? t.name : t.sym;
                    const size = Math.floor(Math.min(t.w / (label.length * (kr ? 1.02 : 0.66) + (kr ? 0.3 : 0)), t.h * 0.42, big ? 26 : 15));  // 칸에 맞춘 글자 크기 (한글 이름은 글자가 넓다)
                    let text = '';
                    if (size >= 8) {
                        text = `<b style="font-size:${size}px">${esc(label)}</b>`;
                        const small = Math.min(Math.round(size * 0.62), Math.floor(t.w / 3.9));  // 등락률 글자는 칸 너비를 넘지 않게
                        if (small >= 8 && t.h >= size + small + 6) text += `<span style="font-size:${small}px">${signed(pct)}%</span>`;
                    }
                    parts.push(`<div class="mt" data-sym="${esc(t.sym)}" style="left:${t.x}px;top:${t.y}px;width:${t.w - (t.w > 3)}px;height:${t.h - (t.h > 3)}px;background:${heatColor(pct, cap)}">${text}</div>`);
                });
            });
        });
        box.innerHTML = parts.join('');
        const els = mapEls[box.id] = new Map();
        box.querySelectorAll('.mt').forEach((el) => els.set(el.dataset.sym, el));
    }
