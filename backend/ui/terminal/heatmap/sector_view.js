
    // 시장 페이지의 히트맵: 섹터 11개만 크게 보여준다 (칸 크기 = S&P 500 안의 비중, 색 = 비중을 반영한 평균 등락). 종목별 지도는 눌러서 연다
    const SECTOR_SHORT = { '리츠·부동산': '리츠', '커뮤니케이션': '통신', '경기소비재': '경기소비', '필수소비재': '필수소비', '유틸리티': '유틸', '헬스케어': '헬스' };
    function renderSectorHeat(box) {
        const W = box.clientWidth, H = box.clientHeight;
        if (!W || !H) return;
        const cap = { d1: 2, d5: 4, d20: 8 }[sectorTf];  // 섹터는 종목보다 덜 움직이므로 이 등락률(%)에서 색이 가장 진해진다
        const avg = (items, key) => { const sum = items.reduce((t, r) => t + r.w, 0); return sum ? items.reduce((t, r) => t + r.w * (r[key] || 0), 0) / sum : 0; };
        box.innerHTML = squarify(groupBy(mapRows, 'sector'), 0, 0, W, H).map((sec) => {
            const pct = avg(sec.items, sectorTf), fit = (label) => Math.floor(Math.min(sec.w / (label.length * 1.05 + 0.6), sec.h * 0.3, 19));
            const label = fit(sec.name) >= 10 ? sec.name : SECTOR_SHORT[sec.name] || sec.name, name = fit(label), num = Math.max(9, Math.round(name * 0.82));  // 좁은 칸은 줄인 이름으로
            const text = name >= 9 ? `<b style="font-size:${name}px">${esc(label)}</b>${sec.h >= name + num + 8 ? `<span style="font-size:${num}px">${signed(pct)}%</span>` : ''}` : sec.w > 30 && sec.h > 12 ? `<span style="font-size:9px">${signed(pct)}</span>` : '';
            const tip = `${sec.name} · 비중 ${sec.v.toFixed(1)}% · ${sec.items.length}종목 · 1D ${signed(avg(sec.items, 'd1'))}% · 5D ${signed(avg(sec.items, 'd5'))}% · 20D ${signed(avg(sec.items, 'd20'))}%`;
            return `<div class="st" title="${esc(tip)}" style="left:${sec.x}px;top:${sec.y}px;width:${sec.w - 1}px;height:${sec.h - 1}px;background:${heatColor(pct, cap)}">${text}</div>`;
        }).join('');
    }
