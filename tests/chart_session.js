'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');
const settle = () => new Promise(resolve => setImmediate(resolve));

function mount(parts, feed, period, opts, candles) {
    const calls = [], sockets = [], tasks = new Map(), nodes = new Map();
    let sequence = 1;
    function node(name) {
        if (!nodes.has(name)) nodes.set(name, {querySelector: node, offsetParent: {}});
        return nodes.get(name);
    }
    function plan(fn, ms) {
        tasks.set(++sequence, {fn, ms});
        return sequence;
    }
    class Socket {
        constructor() { this.sent = []; sockets.push(this); this.readyState = 1; }
        send(line) { this.sent.push(JSON.parse(line)); }
        emit(data) { this.onmessage({data: JSON.stringify(data)}); }
        close() { this.readyState = 3; if (this.onclose) this.onclose(); }
    }
    const chart = {};
    for (const op of ['setStyles', 'setPriceVolumePrecision', 'applyNewData', 'updateData',
            'resize', 'createIndicator', 'removeIndicator', 'createOverlay', 'removeOverlay']) {
        chart[op] = (...args) => { calls.push([op, ...args]); return 'pane'; };
    }
    const events = {
        document: {}, liveCharts: new Set(), DRAW_TOOLS: [], chartInds: [], IND_MAIN: ['MA'],
        getComputedStyle: () => ({getPropertyValue: () => ''}),
        ResizeObserver: class { observe() {} disconnect() { calls.push(['disconnect']); } },
        esc: String, liveNames: () => 'mock',
        loadKlc: async () => {}, klinecharts: {init: () => chart, dispose: () => calls.push(['dispose'])},
        setInterval: plan, clearInterval: key => tasks.delete(key),
        setTimeout: plan, clearTimeout: key => tasks.delete(key),
        TF_SEC: {m: 60, D: 86400}, TF_BINANCE: {m: '1m'},
        HL_REST: 'mock', HL_WS: 'mock', BN_REST: 'mock', BN_WS: 'mock', WebSocket: Socket,
        watchTick: (sym, fn) => { events.tick = fn; return () => calls.push(['unwatch']); },
        bindCellSearch: () => {},
        getJSON: async () => candles(),
        fetch: async () => ({ok: true, json: async () => candles()}),
    };
    const scope = vm.createContext(events);
    for (const [file, source] of Object.entries(parts)) {
        if (/^terminal\/charts\/(live|realtime\/\w+)\.js$/.test(file)) {
            vm.runInContext(source, scope, {filename: file});
        }
    }
    const stop = scope.liveChart(node('box'), feed, period, opts);
    return {events, sockets, node, calls, tasks, stop,
        latest: () => calls.filter(row => row[0] === 'updateData').at(-1)?.[1]};
}

module.exports = async function chartSession(parts) {
    const t = 1704153600;
    const bar = (sec, close) => [sec, 97, 104, 93, close, 200];
    const rows = [bar(t - 60, 100), bar(t, 101)];
    const yahoo = {kind: 'yahoo', sym: 'EXAMPLE'};
    const x = mount(parts, yahoo, 'm', {inds: ['MA']}, () => ({rows}));
    await settle();
    assert.equal(x.node('.rt-chg').textContent, '+1.00%');
    assert.equal(x.calls.find(r => r[0] === 'createIndicator')[1].name, 'MA');
    const delta = x.events.liveVolumeDelta();
    assert.equal(delta({size: 20}), 20);
    assert.equal(delta({vol: 16}), 0);
    assert.equal(delta({size: 4}), 0);
    assert.equal(delta({vol: 19}), 3);
    assert.equal(delta({vol: 3}), 0);
    assert.equal(delta({vol: 7}), 4);
    const header = {};
    const latency = x.events.yahooLatency('TEST=F', {}, header, () => {});
    assert.match(header.innerHTML, /rt-late/);
    latency.tickStatus({time: Date.now()}, {});
    assert.match(header.innerHTML, /rt-late/);
    latency.tickStatus({src: 'direct'}, {});
    assert.doesNotMatch(header.innerHTML, /rt-late/);
    const candles = [{raw: 20}];
    const updated = [];
    x.events.updateRecentBars(candles, [[21], [5], [20], [17], [21], [22]], b => updated.push(b.raw));
    assert.deepEqual(updated, [20, 21, 22]);
    assert.equal(candles.length, 3);
    const [entry] = x.events.liveCharts;
    entry.setInds(['VOL']);
    assert.equal(x.calls.filter(r => r[0] === 'removeIndicator').length, 1);
    x.node('.rt-draw').onchange({target: {value: 'clear'}});
    assert.equal(x.calls.at(-1)[0], 'removeOverlay');
    x.events.tick({price: 102, time: t * 1000, vol: 600});
    x.events.tick({price: 115, time: t * 1000, vol: 610, stale: true});
    assert.equal(x.latest().volume, 210);
    assert.equal(x.latest().close, 102);
    x.events.tick({price: 110, time: (t + 61) * 1000, vol: 622});
    assert.equal(x.latest().timestamp, (t + 60) * 1000);
    assert.equal(x.latest().volume, 12);
    assert.equal(x.node('.rt-chg').textContent, '+10.00%');
    x.events.tick({price: 1, time: (t - 10) * 1000});
    assert.equal(x.latest().close, 110);
    x.stop();
    const afterClose = x.calls.length;
    x.events.tick({price: 105, time: (t + 120) * 1000});
    x.stop();
    assert.equal(x.calls.length, afterClose);
    assert.equal(x.tasks.size, 0);
    assert.equal(x.events.liveCharts.size, 0);
    assert.ok(x.calls.some(r => r[0] === 'unwatch'));

    for (const tf of ['D', 'W']) {
        const d = mount(parts, yahoo, tf, {}, () => ({rows, open: false}));
        await settle();
        assert.equal([...d.tasks.values()][0].ms, 300000);
        d.events.tick({price: 98, time: (t + 86401) * 1000});
        assert.equal(d.latest().timestamp, (tf === 'D' ? t + 86401 : t) * 1000);
        d.stop();
    }

    const macro = mount(parts, {kind: 'lab', sym: 'EXAMPLE'}, 'D', {},
        () => ({t: [1], v: [5], freq: 'M'}));
    await settle();
    assert.equal(macro.calls.find(r => r[0] === 'applyNewData')[1][0].timestamp, 86400000);
    assert.match(macro.node('.rt-src').textContent, /FRED/);
    macro.stop();

    for (const kind of ['hl', 'bnf', 'bn']) {
        const asset = {kind, sym: 'TEST'};
        const row = {t: t * 1000, s: 'TEST', i: '1m', o: 10, h: 12, l: 9, c: 11, v: 3};
        const crypto = mount(parts, asset, 'm', {},
            () => kind === 'hl' ? [row] : [[t * 1000, 10, 12, 9, 11, 3]]);
        await settle();
        const ws = crypto.sockets[0];
        ws.onopen();
        assert.equal(ws.sent.length, kind === 'hl' ? 2 : 0);
        ws.emit(kind === 'hl' ? {channel: 'trades', data: [{coin: 'TEST', px: 14}]}
            : {data: {e: 'aggTrade', p: 14}});
        assert.equal(crypto.latest().high, 14);
        const next = {...row, t: row.t + 60000};
        ws.emit(kind === 'hl' ? {channel: 'candle', data: next} : {data: {k: next}});
        assert.equal(crypto.latest().timestamp, next.t);
        ws.emit(kind === 'hl' ? {channel: 'candle', data: row} : {data: {k: row}});
        assert.equal(crypto.latest().timestamp, next.t);
        const inFlight = ws.onmessage;
        crypto.stop();
        const count = crypto.calls.length;
        inFlight({data: JSON.stringify(kind === 'hl'
            ? {channel: 'trades', data: [{coin: 'TEST', px: 77}]}
            : {data: {e: 'aggTrade', p: 77}})});
        assert.equal(crypto.calls.length, count);
        assert.equal(ws.readyState, 3);
        assert.equal(crypto.tasks.size, 0);
    }

    const pending = mount(parts, yahoo, 'm', {}, () => { throw new Error('unexpected read'); });
    pending.stop();
    await settle();
    assert.equal(pending.calls.length, 0);
    const reconnect = mount(parts, {kind: 'bn', sym: 'TEST'}, 'm', {},
        () => [[t * 1000, 10, 12, 9, 11, 3]]);
    await settle();
    const previous = reconnect.sockets[0];
    const queued = previous.onmessage;
    previous.close();
    assert.equal(reconnect.tasks.size, 1);
    const [key, timer] = [...reconnect.tasks][0];
    reconnect.tasks.delete(key);
    timer.fn();
    assert.equal(reconnect.sockets.length, 2);
    queued({data: JSON.stringify({data: {e: 'aggTrade', p: 77}})});
    assert.equal(reconnect.latest(), undefined);
    reconnect.sockets[1].emit({data: {e: 'aggTrade', p: 12}});
    assert.equal(reconnect.latest().close, 12);
    reconnect.sockets[1].close();
    assert.equal(reconnect.tasks.size, 1);
    reconnect.stop();
    assert.equal(reconnect.tasks.size, 0);

    const waiting = [];
    let reads = 0;
    const pollRace = mount(parts, yahoo, 'm', {}, () => ++reads === 1
        ? {rows} : new Promise(resolve => waiting.push(resolve)));
    await settle();
    const refresh = [...pollRace.tasks.values()][0].fn;
    const first = refresh(), second = refresh();
    waiting[1]({rows: [bar(t, 105)]});
    await second;
    waiting[0]({rows});
    await first;
    assert.equal(pollRace.latest().close, 105);
    const third = refresh();
    pollRace.events.tick({price: 110, time: t * 1000});
    waiting[2]({rows: [bar(t, 102)]});
    await third;
    assert.equal(pollRace.latest().close, 110);
    pollRace.stop();

    const daily = mount(parts, yahoo, 'm', {}, () => ({rows, tf: 'D'}));
    await settle();
    assert.equal(daily.events.tick, undefined);
    assert.equal(daily.tasks.size, 0);
    daily.stop();
    let misses = 0;
    const fallback = mount(parts, {kind: 'bnf', sym: 'TEST', alts: [yahoo]}, 'm', {},
        () => ++misses === 1 ? [] : {rows});
    await settle();
    assert.equal(misses, 2);
    assert.equal(fallback.sockets.length, 0);
    assert.equal(typeof fallback.events.tick, 'function');
    fallback.stop();
    let deliver;
    const cancelled = mount(parts, {kind: 'bn', sym: 'TEST'}, 'm', {},
        () => new Promise(resolve => {deliver = resolve;}));
    await settle();
    cancelled.stop();
    deliver([[t * 1000, 10, 12, 9, 11, 3]]);
    await settle();
    assert.equal(cancelled.sockets.length, 0);

    let failures = 0;
    const failed = mount(parts, {kind: 'none', sym: 'NONE'}, 'D', {onFail: () => failures++});
    await settle();
    assert.equal(failures, 1);
    assert.equal(failed.events.liveCharts.size, 0);
};
module.exports.mount = mount;

