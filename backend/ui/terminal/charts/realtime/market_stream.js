    function watchMarketChart({sym, tf, data, box, series, nameBox, say, stops, isClosed}) {
        const {setAll, onPrice, addVolume, reconcile} = series;
        const {idle, update, tickStatus} = yahooLatency(sym, data, nameBox, say);
        setAll(data.rows, data.gmtoffset || 0);
        if (data.tf && data.tf !== tf) { say('Yahoo · 이 종목은 일봉만 있습니다', false); return; }  // 분봉이 없는 종목(거래가 뜸한 옵션·펀드): 서버가 일봉을 대신 준 것. 틱을 붙이지 않는다
        const volumeDelta = liveVolumeDelta();
        let lastAt = 0, revision = 0;
        const seen = {};  // 출처 -> 이 차트에 값을 준 마지막 때
        // 틱은 Yahoo 스트림과 서버가 모은 값(구글·네이버·Finnhub 체결)에서 온다. 거래량은 Yahoo의 그날 누적 거래량이 늘어난 만큼 더하고, 그것이 안 오는 종목이면 체결 수량을 더한다 (두 번 세지 않게)
        stops.push(watchTick(sym, (tick) => {
            if (isClosed()) return;
            const added = volumeDelta(tick);
            if (tick.stale) {
                if (added) { revision++; addVolume(added); }
                return;
            }
            revision++;
            lastAt = seen[tick.src || 'y'] = Date.now();
            onPrice(tick.price, tick.time > 1e12 ? tick.time : Date.now(), added);
            tickStatus(tick, seen);
        }));
        idle();
        stops.push(pollQuietCandles({sym, tf, data, box, reconcile, update, idle,
            lastTick: () => lastAt, revision: () => revision, isClosed}));
    }
