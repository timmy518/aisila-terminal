
    // 막대를 누르면 그 회의 뒤의 확률을 보여준다. 보기는 둘:
    //   구간 확률(range) = 회의마다의 인상·인하 확률을 이어 붙인 목표금리 구간별 확률 (CME FedWatch·인베스팅 금리 모니터 방식)
    //   누적 변화(move)  = 예상 금리가 지금보다 얼마나 움직였는지를 가까운 두 칸으로만 나눈 간이 표시
    function renderFomc() {
        const f = macro.fomc, ind = macro.indicators;
        if (!f || !f.path || !f.path.length) { $('fomc').innerHTML = '<div class="empty">회의 일정이 없습니다. 게시본에서는 연준 웹 일정 수집을 중지했습니다.</div>'; return; }
        fomcPick = Math.min(fomcPick, f.path.length - 1);
        const pick = f.path[fomcPick];
        const now = ind && ind.target[0] != null ? ind.target : f.base;  // 현재 목표금리 구간
        const target = now ? ` · 현재 ${now[0].toFixed(2)}~${now[1].toFixed(2)}%` : '';
        const row = (label, pct, text, cls) => `<div class="odds${cls}"><span>${label}</span><span class="bar"><i style="width:${pct}%"></i></span><span style="text-align:right">${text}</span></div>`;
        const byRange = fomcMode === 'range' && pick.ranges;  // 재시작 전 서버는 구간 확률을 주지 않는다
        const odds = byRange
            ? pick.ranges.map((r) => row(`${r.lo.toFixed(2)}~${r.hi.toFixed(2)}`, r.pct, `${r.pct.toFixed(1)}%`, now && r.lo === now[0] ? ' now' : '')).join('')
            : (pick.odds || (fomcPick === 0 && f.odds) || []).map((o) => row(esc(o.label), o.pct, `${o.pct}%`, '')).join('');
        const head = `${monthDay(pick.date)} 회의 뒤 (미국 날짜) · ${byRange ? '목표금리 구간별 확률' : '지금 대비 누적'}${target}`;
        const rates = f.path.map((p) => p.after), lo = Math.min(f.path[0].before, ...rates), span = (Math.max(f.path[0].before, ...rates) - lo) || 1;
        const bars = f.path.map((p, i) => `<div data-i="${i}" class="${i === fomcPick ? 'sel' : ''}"><b>${p.after.toFixed(2)}%</b><i style="height:${Math.round(8 + (p.after - lo) / span * 36)}px"></i>${monthDay(p.date)}</div>`).join('');
        $('fomc').innerHTML = `<div class="g-note">${head}</div><div class="odds-list">${odds}</div>`
            + `<div class="g-note" style="margin-top:4px">회의별 예상 금리 · 연방기금 선물 가격으로 추정</div><div class="path">${bars}</div>`;
    }

