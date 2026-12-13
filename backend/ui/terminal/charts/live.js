
    // 상자 하나에 실시간 차트를 그린다. 돌려주는 함수를 부르면 흐름을 끊고 차트를 치운다. opts: ma(이동평균 기간들), inds(이 차트만의 지표), onFail(봉을 못 받았을 때 대신 할 일)
    function liveChart(box, feed, tf, opts) {
        const stops = [], maParams = (opts && opts.ma) || [20, 60];
        let dead = false, chart = null, entry = null;
        const {head, body, say} = liveChartFrame(box, feed, opts);
        const stop = () => {
            if (dead) return;
            dead = true;
            for (const fn of stops.splice(0)) {
                try { fn(); } catch (e) { /* 이미 닫힌 자원 */ }
            }
            if (entry) liveCharts.delete(entry);
            if (chart) klinecharts.dispose(body);
        };
        (async () => {
            await loadKlc();
            if (dead) return;
            chart = klinecharts.init(body, { styles: 'dark', locale: 'ko-KR', timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Seoul' });
            applyLiveStyles(chart);
            entry = liveIndicatorControls(chart, maParams, opts);
            liveCharts.add(entry);
            stops.push(bindLiveCanvas(head, body, chart));
            const {setAll, onPrice, addVolume, reconcile, exchange} = liveSeries(chart, head, tf);
            const nameBox = head.querySelector('b'), tries = [feed].concat(feed.alts || []);
            let hunted = false;
            for (let k = 0; k < tries.length; k++) {
                feed = tries[k];
                nameBox.textContent = feed.label ? feed.label + ' 무기한' : feed.sym;
                try {
                    if (feed.kind === 'none') throw new Error(feed.why);
                    if (feed.kind === 'lab') {  // 경제 지표·각국 금리: 랩 탭과 같은 통로(FRED). 일별·월별 자료라 실시간이 아니고, 위의 주기 단추와 무관하게 그 자료의 주기로 그린다
                        const data = await getJSON('/api/mkt/lab/series?key=' + encodeURIComponent(feed.sym));
                        if (dead) return;
                        paintEconomicSeries(data, feed, chart, setAll, nameBox, say);
                    } else if (feed.kind !== 'yahoo') {
                        const iv = TF_BINANCE[tf], pair = feed.sym.toLowerCase(), venue = feed.kind === 'hl' ? 'Hyperliquid' : feed.kind === 'bnf' ? '바이낸스 선물' : '바이낸스';
                        const rows = await cryptoHistory(feed, iv, tf);
                        if (dead) return;
                        if (!rows || !rows.length) throw new Error(`${venue} 404`);
                        setAll(rows);
                        const live = feed;
                        const {onBar, onDeal} = exchange();
                        watchCrypto(live, iv, pair, venue, onBar, onDeal, say, stops, () => dead);
                    } else {
                        const sym = feed.sym, data = await getJSON(`/api/mkt/candles?sym=${encodeURIComponent(sym)}&tf=${tf}`);
                        if (dead) return;
                        const {idle, update, tickStatus} = yahooLatency(sym, data, nameBox, say);
                        setAll(data.rows, data.gmtoffset || 0);
                        if (data.tf && data.tf !== tf) { say('Yahoo · 이 종목은 일봉만 있습니다', false); return; }  // 분봉이 없는 종목(거래가 뜸한 옵션·펀드): 서버가 일봉을 대신 준 것. 틱을 붙이지 않는다
                        const volumeDelta = liveVolumeDelta();
                        let lastAt = 0, revision = 0;
                        const seen = {};  // 출처 -> 이 차트에 값을 준 마지막 때
                        // 틱은 Yahoo 스트림과 서버가 모은 값(구글·네이버·Finnhub 체결)에서 온다. 거래량은 Yahoo의 그날 누적 거래량이 늘어난 만큼 더하고, 그것이 안 오는 종목이면 체결 수량을 더한다 (두 번 세지 않게)
                        stops.push(watchTick(sym, (tick) => {
                            if (dead) return;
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
                            lastTick: () => lastAt, revision: () => revision, isClosed: () => dead}));
                    }
                    return;
                } catch (err) {
                    if (dead) return;
                    if (k + 1 < tries.length) continue;
                    if (!hunted && feed.kind === 'yahoo' && opts && opts.symbol) {  // 풀이로 못 찾았으면 이름으로 검색해 본다
                        hunted = true;
                        const found = await findSymbol(opts.symbol, tries);
                        if (dead) return;
                        if (found) { tries.push({ kind: 'yahoo', sym: found }); continue; }
                    }
                    if (opts && opts.onFail) { stop(); return opts.onFail(); }
                    unavailableChart(box, nameBox, feed, opts, say, err);
                }
            }
        })().catch((err) => say(err.message || '차트를 그리지 못했습니다', false));
        return stop;
    }
