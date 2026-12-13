    let rsChartStop = null, rsTickStop = null;
    // 리서치 머리의 현재가를 실시간 값으로 고친다: 정규장에는 큰 숫자와 등락, 장외 시간에는 그 아래의 프리마켓·시간외 줄
    function rsLiveTick(tick) {
        const s = rs.summary, session = rsKorean(rsSym) ? krSession() : marketStatus()[0];
        if (!s || tick.stale || tick.sym !== s.sym || !(tick.price > 0) || (session === '휴장' || session === '장 닫힘')) return;
        if (session === '정규장') {
            const base = rsKorean(rsSym) ? s.prev : s.state === 'REGULAR' ? s.price - (s.change || 0) : s.price, px = $('rs-px'), chg = $('rs-chg');  // 장이 열리기 전에 받아 둔 자료면 그 가격이 곧 전일 종가다
            if (!px || !chg || !base) return;
            const diff = tick.price - base, pct = diff / base * 100;
            px.textContent = rsMoney(tick.price);
            chg.textContent = `${diff > 0 ? '+' : ''}${diff.toFixed(2)} (${pctText(pct)})`;
            chg.className = tone(pct);
        } else if ($('rs-ext') && s.price) {
            const pct = (tick.price / s.price - 1) * 100;
            $('rs-ext').innerHTML = `<small>${rsKorean(rsSym) ? session : session === '프리마켓' ? '프리마켓' : '시간외'} ${rsMoney(tick.price)} <span class="${tone(pct)}">${pctText(pct)}</span></small>`;
        }
    }
    function rsChart() {  // 일봉에 20·60·120일 이동평균. 장중에는 Yahoo 틱으로 마지막 봉이 움직인다
        const s = rs.summary;
        if (!s || rsChartFor === s.sym) return;
        rsChartFor = s.sym;
        if (rsChartStop) rsChartStop();
        if (rsTickStop) rsTickStop();
        rsTickStop = watchTick(s.sym, rsLiveTick);
        const prefix = /nasdaq/i.test(s.exchange || '') ? 'NASDAQ:' : /^NYSE$/i.test(s.exchange || '') ? 'NYSE:' : /arca|american/i.test(s.exchange || '') ? 'AMEX:' : '';
        rsChartStop = liveChart($('rs-chart'), { kind: 'yahoo', sym: s.sym }, 'D', { ma: [20, 60, 120], inds: ['MA', 'VOL'], onFail: () => { if (rsChartFor !== s.sym) return; $('rs-chart').innerHTML = ''; tvWidget($('rs-chart'), rsKorean(s.sym) ? 'KRX:' + s.sym.slice(0, 6) : prefix + s.sym.replace('-', '.'), 'D', { allow_symbol_change: false, studies: ['STD;SMA'] }); } });
    }

    function rsRenderVol() {
        const v = rs.intraday;
        if (!v) { $('rs-vol').innerHTML = rs.intradayErr ? noData : ''; return; }
        const mine = v.today[v.last], usual = v.avg[v.last], diff = usual ? (mine / usual - 1) * 100 : null;
        $('rs-vol-sub').innerHTML = `${monthDay(v.date)} 기준 · 누적 ${big(mine)} · 같은 시각 ${v.days}일 평균 ${big(usual)} <span class="${tone(diff)}">${pctText(diff, 0)}</span> · 하루 평균 ${big(v.avg[77])}`;
        const xs = v.today.map((_, i) => { const m = (v.opening || 570) + i * 5; return `${pad(Math.floor(m / 60))}:${pad(m % 60)}`; });
        plot($('rs-vol'), { xs, yFmt: big, y2Fmt: (x) => x.toFixed(2), zero: true, tipX: (x) => `${x} (${rsKorean(rsSym) ? '한국 시각' : '미 동부'})`,
            series: [{ name: '평균', color: '#888', dash: true, ys: v.avg }, { name: '누적 거래량', color: 'var(--text-accent)', width: 2, ys: v.today }, { name: '주가', color: 'var(--text-blue)', axis: 'r', width: 1, ys: v.price }] });
    }

