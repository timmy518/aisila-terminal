    function rsRenderTarget() {
        const a = rs.analyst, price = rs.summary && rs.summary.price;
        if (!a || !a.count || !a.mean) {
            $('rs-target-sub').textContent = '애널리스트 컨센서스';  // 앞 종목의 문구가 남지 않게
            $('rs-target').innerHTML = a || rs.analystErr ? '<div class="empty">애널리스트 자료가 없습니다 (ETF·지수 등)</div>' : '<div class="empty">불러오는 중...</div>';
            return;
        }
        const votes = a.buy + a.hold + a.sell || 1, upside = price ? (a.mean / price - 1) * 100 : null;
        const at = (v) => Math.max(0, Math.min(100, (v - a.low) / ((a.high - a.low) || 1) * 100)).toFixed(1);
        // basis 3m: 최근 3개월 안에 의견을 낸 애널리스트만 센 합의치 (나스닥 제공, TipRanks와 같은 기준). all: 오래된 의견까지 포함한 Yahoo 합의치
        $('rs-target-sub').textContent = `애널리스트 ${a.count}명 · ${RS_RATING[a.rating] || ''} 의견${a.basis === '3m' ? ' · 최근 3개월' : ''}`;
        const third = a.median != null ? kvCell('중간값', rsMoney(a.median)) : a.all ? kvCell('전체 평균', rsMoney(a.all.mean), '', `<em class="flat" title="오래된 의견까지 포함한 전체 애널리스트 평균 (Yahoo)">${a.all.count}명</em>`) : kvCell('중간값', '–');
        const firms = new Set();  // 증권사마다 가장 최근 의견 하나만 보여준다 (같은 곳의 지난 의견이 줄줄이 반복되지 않게)
        const fromTr = a.source === 'tipranks', who = (r) => r.firm + '|' + (r.name || '');  // TipRanks 목록은 애널리스트 단위, Yahoo 목록은 증권사 단위
        const recent = a.recent.filter((r) => r.ts > Date.now() / 1000 - 365 * 86400 && !firms.has(who(r)) && firms.add(who(r))).slice(0, fromTr ? 60 : 20).map((r) => {  // 1년 넘은 의견은 뺀다
            const [grade, cls] = gradeOf(r.to), up = r.pt && price ? (r.pt / price - 1) * 100 : null;
            const pt = r.pt ? (r.ptPrior && r.ptPrior !== r.pt ? `<span class="flat">${rsMoney(r.ptPrior, 0)} →</span> ${rsMoney(r.pt, 0)}` : rsMoney(r.pt, 0)) : '–';
            const person = r.name ? ` <small>${esc(r.name)}${r.stars != null ? ` ★${Number(r.stars).toFixed(1)}` : ''}</small>` : '';
            return `<div class="rs-row rs-rating"><div><span class="firm">${esc(r.firm)}</span>${person}<br><span class="tag ${cls}">${grade}</span> <small>${RS_ACTION[r.action] || ''} · ${dateText(r.ts)}${r.to && !fromTr ? ' · ' + esc(r.to) : ''}</small></div>`
                + `<div class="r">${pt}<br><small class="${tone(up)}">${up == null ? '' : pctText(up)}</small></div></div>`;
        }).join('');
        $('rs-target').innerHTML = `<div class="rs-target"><div class="kv" style="margin:-8px -8px 0">${kvCell('평균 목표가', rsMoney(a.mean), '', `<em class="${tone(upside)}">${pctText(upside)}</em>`)}${kvCell('현재가', rsMoney(price))}${third}${kvCell('의견 수', `${a.count}명`)}</div>`
            + `<div><div class="rs-votes"><i style="width:${a.buy / votes * 100}%;background:var(--text-up)"></i><i style="width:${a.hold / votes * 100}%;background:#666"></i><i style="width:${a.sell / votes * 100}%;background:var(--text-down)"></i></div>`
            + `<small style="color:var(--text-dim);font-size:11px"><span class="up">매수 ${a.buy}</span> · 보유 ${a.hold} · <span class="down">매도 ${a.sell}</span></small></div>`
            + `<div><div class="rs-tbar">${price ? `<i style="left:${at(price)}%;background:#fff"></i><span style="left:${at(price)}%;color:#fff">현재</span>` : ''}<i style="left:${at(a.mean)}%;background:var(--text-accent)"></i></div>`
            + `<div style="display:flex;justify-content:space-between;font-size:11px;color:var(--text-dim)"><span>최저 ${rsMoney(a.low, 0)}</span><span style="color:var(--text-accent)">평균 ${rsMoney(a.mean)}</span><span>최고 ${rsMoney(a.high, 0)}</span></div></div></div>`
            + trBar() + `<div class="rs-list" style="max-height:300px">${rs.trRows ? trList(rs.trRows, price) || '<div class="empty">TipRanks에 최근 1년 의견이 없습니다</div>' : recent || '<div class="empty">최근 의견 변경 없음</div>'}</div>`;
    }
