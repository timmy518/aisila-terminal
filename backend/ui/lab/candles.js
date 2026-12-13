    // 봉: 어떤 자료든 봉으로 그릴 수 있다. 시가·고가·저가가 있는 자료(Yahoo)는 그 값을 쓰고, 값 하나만 있는 자료(FRED 등과 공식 결과)는
    // 앞 값을 시가로 삼아 '앞 값 → 이번 값'의 봉을 만든다. 봉 기간을 주·월·분기·연으로 고르면 그 기간의 첫 시가·최고·최저·마지막 값으로 묶는다
    const hasOhlc = (s) => !!(s.o && s.h && s.l), coarser = (s, period) => !!period && FREQ_ORDER[period] > FREQ_ORDER[F.freqOf(s)];
    const bucketOf = (period, day) => (period === 'W' ? weekKey(day) : period === 'M' ? monthKey(day) : period === 'Q' ? Math.floor(monthKey(day) / 3) : Math.floor(monthKey(day) / 12));
    function candlesOf(s, period) {
        const real = hasOhlc(s), group = coarser(s, period), ok = (x) => typeof x === 'number' && isFinite(x), out = { t: [], v: [], o: [], h: [], l: [] };
        let prev = NaN, key = null;
        s.t.forEach((day, i) => {
            const close = s.v[i];
            if (!ok(close)) return;
            const usable = (x) => ok(x) && (x > 0 || close <= 0);  // 가격 자료에서 0으로 온 시가·저가는 빈값으로 본다
            const open = real && usable(s.o[i]) ? s.o[i] : ok(prev) ? prev : close;
            const high = Math.max(open, close, real && ok(s.h[i]) ? s.h[i] : -Infinity), low = Math.min(open, close, real && usable(s.l[i]) ? s.l[i] : Infinity);
            const k = group ? bucketOf(period, day) : null, n = out.t.length - 1;
            if (group && k === key) { out.v[n] = close; if (high > out.h[n]) out.h[n] = high; if (low < out.l[n]) out.l[n] = low; }  // 묶은 봉은 그 기간의 첫 날 자리에 둔다
            else { out.t.push(day); out.v.push(close); out.o.push(open); out.h.push(high); out.l.push(low); key = k; }
            prev = close;
        });
        return out;
    }
    function candleNote(s, period) {
        const unit = coarser(s, period) ? CANDLES.find((c) => c[0] === period)[1] : `${FREQ_NAME[F.freqOf(s)]}봉`;
        const kept = period && !coarser(s, period) ? ` · 자료가 ${FREQ_NAME[F.freqOf(s)]} 단위라 더 잘게는 못 나눕니다` : '';
        return hasOhlc(s) ? `${unit} · 시가·고가·저가는 자료의 값${kept}` : `${unit} · 값이 하나뿐인 자료라 시가는 앞 값, 고가·저가는 그 사이의 값으로 만든 봉${kept}`;
    }
