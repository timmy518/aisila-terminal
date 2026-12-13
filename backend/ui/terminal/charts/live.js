
    // 상자 하나에 실시간 차트를 그린다. 돌려주는 함수를 부르면 흐름을 끊고 차트를 치운다. opts: ma(이동평균 기간들), inds(이 차트만의 지표), onFail(봉을 못 받았을 때 대신 할 일)
    function liveChart(box, feed, tf, opts) {
        const stops = [], maParams = (opts && opts.ma) || [20, 60];
        let dead = false, chart = null, entry = null;
        const symBox = opts && opts.onSymbol ? `<input class="rt-sym" value="${esc(opts.symbol || feed.sym)}" spellcheck="false" autocomplete="off" aria-label="이 칸의 종목" title="이 칸의 종목 바꾸기: 이름이나 티커를 치면 후보가 나온다. TradingView식 이름도 된다 — NYMEX:CL1! · CME_MINI:ES1! · TVC:US10Y · KRX:005930 · OANDA:XAUUSD · BINANCE:BTCUSDT.P · FRED:DGS10">` : '';
        box.innerHTML = `<div class="rt"><div class="rt-head">${symBox}<b>${esc(feed.label ? feed.label + ' 무기한' : feed.sym)}</b><span class="rt-px"></span><span class="rt-chg"></span>`
            + (opts && opts.swap ? `<button type="button" class="chip rt-swap" title="${esc(opts.swap.tip)}">${esc(opts.swap.label)}</button>` : '')
            + `<select class="rt-draw" title="차트 위에 그리기: 고른 뒤 차트에서 점을 찍는다. 그린 것은 끌어서 옮길 수 있다"><option value="">그리기</option>${DRAW_TOOLS.map(([id, name]) => `<option value="${id}">${name}</option>`).join('')}<option value="clear">모두 지우기</option></select>`
            + `<span class="rt-src dead">불러오는 중</span></div><div class="rt-body"></div></div>`;
        const head = box.querySelector('.rt-head'), body = box.querySelector('.rt-body'), say = (text, live) => { const n = head.querySelector('.rt-src'); n.textContent = text; n.className = 'rt-src ' + (live ? 'live' : 'dead'); };
        const symInput = head.querySelector('.rt-sym');
        if (symInput) bindCellSearch(symInput, opts.onSymbol);
        if (opts && opts.swap) head.querySelector('.rt-swap').onclick = () => opts.onSymbol(opts.swap.to);
        const stop = () => { dead = true; stops.forEach((fn) => { try { fn(); } catch (e) { /* 이미 닫힘 */ } }); if (entry) liveCharts.delete(entry); if (chart) klinecharts.dispose(body); };
        (async () => {
            await loadKlc();
            if (dead) return;
            const up = getComputedStyle(document.documentElement).getPropertyValue('--text-up').trim() || '#22dd66', down = getComputedStyle(document.documentElement).getPropertyValue('--text-down').trim() || '#ff4444';
            const intraday = tf !== 'D' && tf !== 'W';
            chart = klinecharts.init(body, { styles: 'dark', locale: 'ko-KR', timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'Asia/Seoul' });
            chart.setStyles({ grid: { horizontal: { color: '#141414' }, vertical: { color: '#141414' } },
                candle: { bar: { upColor: up, downColor: down, noChangeColor: '#888888', upBorderColor: up, downBorderColor: down, upWickColor: up, downWickColor: down }, tooltip: { text: { size: 11 } } },
                indicator: { tooltip: { text: { size: 11 } } }, xAxis: { tickText: { size: 10 } }, yAxis: { tickText: { size: 10 } } });
            const shown = {};  // 지표 이름 -> 그 지표가 놓인 칸
            const setInds = (list) => {
                Object.keys(shown).forEach((name) => { if (!list.includes(name)) { chart.removeIndicator(shown[name], name); delete shown[name]; } });
                list.forEach((name) => { if (!shown[name]) shown[name] = IND_MAIN.includes(name) ? chart.createIndicator(name === 'MA' ? { name, calcParams: maParams } : name, true, { id: 'candle_pane' }) : chart.createIndicator(name, false, { id: 'pane_' + name, height: name === 'VOL' ? 54 : 72 }); });
            };
            setInds(opts && opts.inds ? opts.inds : chartInds);
            entry = { setInds, fixed: !!(opts && opts.inds) };
            liveCharts.add(entry);
            head.querySelector('.rt-draw').onchange = (ev) => { const tool = ev.target.value; ev.target.value = ''; if (tool === 'clear') chart.removeOverlay(); else if (tool) chart.createOverlay({ name: tool }); };
            const sizer = new ResizeObserver(() => chart.resize());
            sizer.observe(body); stops.push(() => sizer.disconnect());
            let bars = [], prevClose = null, gmt = 0;  // bars: { raw(초), open, high, low, close, vol }
            const dayOf = (x) => Math.floor((x.raw + gmt) / 86400);  // 거래소 날짜
            const paintHead = () => {
                const last = bars[bars.length - 1]; if (!last) return;
                const base = prevClose || (bars.length > 1 ? bars[bars.length - 2].close : last.open), pct = base ? (last.close / base - 1) * 100 : 0, dp = last.close >= 1 ? 2 : 5;
                head.querySelector('.rt-px').textContent = last.close.toLocaleString('en-US', { minimumFractionDigits: dp, maximumFractionDigits: dp });
                const chg = head.querySelector('.rt-chg'); chg.textContent = `${pct >= 0 ? '+' : ''}${pct.toFixed(2)}%`; chg.className = 'rt-chg ' + (pct > 0 ? 'up' : pct < 0 ? 'down' : 'flat');
            };
            const shape = (x) => ({ timestamp: x.raw * 1000, open: x.open, high: x.high, low: x.low, close: x.close, volume: x.vol });
            const paintLast = () => { chart.updateData(shape(bars[bars.length - 1])); paintHead(); };
            const setAll = (rows) => {
                bars = rows.map(([t, o, h, l, c, v]) => ({ raw: t, open: o, high: h, low: l, close: c, vol: v }));
                if (bars.length) chart.setPriceVolumePrecision(bars[bars.length - 1].close >= 1 ? 2 : 5, 0);
                chart.applyNewData(bars.map(shape));
                prevClose = null;  // 등락률의 기준: 분·시간봉이면 전 거래일의 마지막 값, 일·주봉이면 앞 봉
                if (intraday && bars.length) { const today = dayOf(bars[bars.length - 1]); for (let i = bars.length - 1; i >= 0; i--) if (dayOf(bars[i]) < today) { prevClose = bars[i].close; break; } }
                paintHead();
            };
            // 틱 하나를 마지막 봉에 넣는다. 봉의 시간이 넘어갔으면 새 봉을 연다 (일봉은 거래소 날짜가 바뀌었을 때, 주봉은 마지막 봉만 고친다)
            const onPrice = (price, ms, added) => {
                const last = bars[bars.length - 1]; if (!last || !(price > 0)) return;
                const t = Math.floor(ms / 1000), start = intraday ? t - t % TF_SEC[tf] : last.raw;
                const fresh = intraday ? start > last.raw : tf === 'D' && Math.floor((t + gmt) / 86400) > Math.floor((last.raw + gmt) / 86400);
                if (t < last.raw) return;
                if (fresh && intraday && Math.floor((start + gmt) / 86400) > dayOf(last)) prevClose = last.close;  // 날이 바뀌면 기준도 바뀐다
                if (fresh) bars.push({ raw: intraday ? start : t, open: price, high: price, low: price, close: price, vol: added || 0 });
                else { last.high = Math.max(last.high, price); last.low = Math.min(last.low, price); last.close = price; last.vol += added || 0; }
                paintLast();
            };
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
                        const o = data.o || data.v, h = data.h || data.v, l = data.l || data.v;
                        chart.setStyles({ candle: { type: 'area' } });
                        setAll(data.t.map((day, i) => [day * 86400, o[i], h[i], l[i], data.v[i], 0]));
                        nameBox.textContent = `${data.name || feed.sym} ${data.unit || ''}`.trim();
                        say(`FRED · ${{ D: '일별', W: '주별', M: '월별', Q: '분기별', A: '연간' }[data.freq] || ''} 자료 (실시간 아님)`, false);
                    } else if (feed.kind !== 'yahoo') {
                        const iv = TF_BINANCE[tf], pair = feed.sym.toLowerCase(), venue = feed.kind === 'hl' ? 'Hyperliquid' : feed.kind === 'bnf' ? '바이낸스 선물' : '바이낸스';
                        let rows = null;
                        if (feed.kind === 'hl') {
                            const res = await fetch(HL_REST, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ type: 'candleSnapshot', req: { coin: feed.sym, interval: iv, startTime: Date.now() - 1000 * TF_SEC[tf] * 1000, endTime: Date.now() } }) });
                            if (res.ok) rows = (await res.json()).map((x) => [x.t / 1000, +x.o, +x.h, +x.l, +x.c, +x.v]);
                        } else {
                            const hosts = feed.kind === 'bnf' ? [`${BN_REST}/klines`] : ['https://api.binance.com/api/v3/klines', 'https://data-api.binance.vision/api/v3/klines'];
                            for (const host of hosts) { try { rows = (await getJSON(`${host}?symbol=${encodeURIComponent(feed.sym)}&interval=${iv}&limit=1000`)).map((x) => [x[0] / 1000, +x[1], +x[2], +x[3], +x[4], +x[5]]); break; } catch (e) { /* 다음 주소로 */ } }
                        }
                        if (dead) return;
                        if (!rows || !rows.length) throw new Error(`${venue} 404`);
                        setAll(rows);
                        // 봉 흐름은 거래량과 새 봉을 맞추고, 체결 흐름은 체결이 날 때마다 마지막 봉의 값을 고친다
                        const live = feed, onBar = (raw, o, h, l, c, v) => { const last = bars[bars.length - 1], bar = { raw, open: o, high: h, low: l, close: c, vol: v }; if (last && raw === last.raw) bars[bars.length - 1] = bar; else if (!last || raw > last.raw) bars.push(bar); else return; paintLast(); };
                        const onDeal = (price) => { const last = bars[bars.length - 1]; if (!last || !(price > 0)) return; last.high = Math.max(last.high, price); last.low = Math.min(last.low, price); last.close = price; paintLast(); };
                        let attempt = 0;
                        const open = () => {
                            if (dead) return;
                            const ws = new WebSocket(live.kind === 'hl' ? HL_WS : live.kind === 'bnf' ? `${BN_WS}/market/stream?streams=${pair}@kline_${iv}/${pair}@aggTrade`
                                : `${['wss://stream.binance.com:9443', 'wss://data-stream.binance.vision'][attempt++ % 2]}/stream?streams=${pair}@kline_${iv}/${pair}@aggTrade`);
                            let ping = null;
                            ws.onopen = () => {
                                say(`● ${venue} 건별 실시간`, true);
                                if (live.kind !== 'hl') return;
                                [{ type: 'candle', coin: live.sym, interval: iv }, { type: 'trades', coin: live.sym }].forEach((subscription) => ws.send(JSON.stringify({ method: 'subscribe', subscription })));
                                ping = setInterval(() => { if (ws.readyState === 1) ws.send('{"method":"ping"}'); }, 45000);  // 조용하면 1분 뒤 끊기므로
                            };
                            ws.onmessage = (ev) => {
                                const msg = JSON.parse(ev.data);
                                if (live.kind === 'hl') {
                                    if (msg.channel === 'trades') (msg.data || []).forEach((t) => { if (t.coin === live.sym) onDeal(+t.px); });
                                    else if (msg.channel === 'candle' && msg.data && msg.data.s === live.sym && msg.data.i === iv) onBar(msg.data.t / 1000, +msg.data.o, +msg.data.h, +msg.data.l, +msg.data.c, +msg.data.v);
                                    return;
                                }
                                const d = msg.data; if (!d) return;
                                if (d.e === 'aggTrade') onDeal(+d.p);
                                else if (d.k) onBar(d.k.t / 1000, +d.k.o, +d.k.h, +d.k.l, +d.k.c, +d.k.v);
                            };
                            ws.onclose = () => { clearInterval(ping); if (!dead) { say('다시 붙는 중', false); setTimeout(open, 3000); } };
                            ws.onerror = () => ws.close();
                            stops.push(() => { ws.onclose = null; clearInterval(ping); ws.close(); });
                        };
                        open();
                    } else {
                        const sym = feed.sym, data = await getJSON(`/api/mkt/candles?sym=${encodeURIComponent(sym)}&tf=${tf}`);
                        if (dead) return;
                        gmt = data.gmtoffset || 0;
                        const title = `${sym} ${data.name && data.name !== sym ? data.name : ''}`.trim();
                        let late = data.delay != null ? data.delay : /=F$/.test(sym) || sym === 'DX-Y.NYB' ? 10 : sym === '^VIX' ? 15 : 0;  // 몇 분 늦게 오는 값인지 (0: 실시간). 서버가 재 준 값, 옛 서버면 부류로 짐작
                        const showName = () => { nameBox.innerHTML = esc(title) + (late ? ' <i class="rt-late" title="무료 출처가 이 종목의 값을 늦게 줍니다 (실시간 출처 없음)">(지연)</i>' : ''); };
                        const idle = () => say(late ? `Yahoo · 약 ${late}분 지연` : '틱을 기다리는 중', false);
                        showName();
                        setAll(data.rows);
                        if (data.tf && data.tf !== tf) { say('Yahoo · 이 종목은 일봉만 있습니다', false); return; }  // 분봉이 없는 종목(거래가 뜸한 옵션·펀드): 서버가 일봉을 대신 준 것. 틱을 붙이지 않는다
                        let lastVol = 0, volAt = 0, lastAt = 0, yahooTicks = 0;
                        const seen = {};  // 출처 -> 이 차트에 값을 준 마지막 때
                        // 틱은 Yahoo 스트림과 서버가 모은 값(구글·네이버·Finnhub 체결)에서 온다. 거래량은 Yahoo의 그날 누적 거래량이 늘어난 만큼 더하고, 그것이 안 오는 종목이면 체결 수량을 더한다 (두 번 세지 않게)
                        stops.push(watchTick(sym, (tick) => {
                            let added = 0;
                            if (tick.vol > 0) { if (lastVol > 0 && tick.vol > lastVol) added = tick.vol - lastVol; lastVol = tick.vol; volAt = Date.now(); }
                            else if (tick.size > 0 && Date.now() - volAt > 600000) added = tick.size;
                            if (tick.stale) { const last = bars[bars.length - 1]; if (added && last) { last.vol += added; paintLast(); } return; }  // 가격은 이미 더 새로운 값을 받았다
                            lastAt = seen[tick.src || 'y'] = Date.now();
                            onPrice(tick.price, tick.time > 1e12 ? tick.time : Date.now(), added);
                            // 늦게 오는 값인지 다시 잰다: 실시간 출처(구글·네이버·체결)가 값을 주면 실시간. Yahoo 틱은 그 시각이 얼마나 지났는지로 (붙자마자 오는 첫 틱은 지난 체결이라 재지 않는다)
                            let now = late;
                            if (tick.src && tick.src !== 'y') now = 0;
                            else if (tick.time > 1e12 && yahooTicks++ > 0) { const lag = Math.round((Date.now() - tick.time) / 60000); now = lag >= 8 && lag <= 45 ? lag : lag < 3 ? 0 : late; }
                            if (now !== late) { late = now; showName(); }
                            if (late) say(`Yahoo · 약 ${late}분 지연`, false); else say('● 실시간 · ' + liveNames(seen), true);
                        }));
                        idle();
                        // 틱이 오지 않는 종목(값을 늦게 주는 선물·해외 종목 등)은 봉 자료를 30초마다 다시 받아 끝부분을 맞춘다. 장이 닫혀 있으면 5분마다
                        const refresh = async () => {
                            if (dead || document.hidden || !box.offsetParent || Date.now() - lastAt < 30000) return;
                            try {
                                const fresh = await getJSON(`/api/mkt/candles?sym=${encodeURIComponent(sym)}&tf=${tf}`);
                                if (dead) return;
                                fresh.rows.slice(-5).forEach(([t, o, h, l, c, v]) => { const end = bars[bars.length - 1]; if (!end || t < end.raw) return; const bar = { raw: t, open: o, high: h, low: l, close: c, vol: v }; if (t === end.raw) bars[bars.length - 1] = bar; else bars.push(bar); chart.updateData(shape(bar)); });
                                paintHead();
                                if (fresh.delay != null && fresh.delay !== late) { late = fresh.delay; showName(); }
                                if (Date.now() - lastAt > 90000) idle();
                            } catch (err) { /* 다음 차례에 다시 */ }
                        };
                        const poll = setInterval(refresh, data.open === false ? 300000 : 30000);
                        stops.push(() => clearInterval(poll));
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
                    const why = feed.kind === 'none' ? err.message : /404/.test(err.message) ? '이 이름은 무료 출처에서 찾지 못했습니다' : '봉을 받지 못했습니다 (서버를 다시 켰는지 확인)';
                    nameBox.textContent = (opts && opts.symbol) || feed.sym;
                    say('받을 수 없음', false);
                    const note = box.querySelector('.rt').appendChild(document.createElement('div'));
                    note.className = 'rt-none';
                    note.innerHTML = `<span>${esc(why)}</span>` + (opts && opts.onWidget ? '<button type="button" class="chip">이 칸만 TradingView 위젯으로 보기</button>' : '');
                    if (opts && opts.onWidget) note.querySelector('button').onclick = opts.onWidget;
                }
            }
        })().catch((err) => say(err.message || '차트를 그리지 못했습니다', false));
        return stop;
    }
