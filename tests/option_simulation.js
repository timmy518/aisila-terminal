'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = async function optionSimulation(parts) {
    const nodes = {};
    const get = key => nodes[key] ||= {};
    let shown;
    const ctx = vm.createContext({
        $: get, bindSearch() {}, chips() {}, opWide: 'all',
        sim: {legs: [{kind: 'S', q: 2}], day: 0},
        opData: {spot: 100, expiries: [{dte: 5.3}, {dte: 3.6}]},
        simPnl: (v, day) => v - 97 + day / 10, simEntry: () => 23,
        normPdf: x => Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI),
        optAtm: () => ({iv: 0.2}), RATE: 0.01,
        big: String, kvCell: (k, v) => k + '=' + v + '|', usd: String,
        plot: (_, data) => { shown = data; },
    });
    for (const [file, source] of Object.entries(parts)) {
        if (/^terminal\/options\/(simulation|simulation\/\w+)\.js$/.test(file))
            vm.runInContext(source, ctx, {filename: file});
    }
    ctx.simDraw();
    assert.equal(get('sim-day').max, 30);
    assert.match(get('sim-stats').innerHTML, /46/);
    assert.equal(shown.xs.length, 121);
    assert.equal(shown.series[0].ys[60], 6);
    assert.equal(shown.series[1].ys[60], 3);
    assert.equal(shown.marks.length, 2);
    assert.equal(shown.marks[1].x, 94);
    ctx.sim.legs = [{kind: 'P', exp: 0, q: 1}, {kind: 'C', exp: 1, q: -1}];
    ctx.sim.day = 12;
    ctx.simDraw();
    assert.equal(ctx.sim.day, 3);
    assert.equal(get('sim-day').max, 3);
    assert.equal(shown.series[1].name, '3일 뒤');
    assert.equal(shown.marks[0].x, 100);
    assert.ok(Math.abs(shown.marks[1].x - 96.64) < 1e-8);
    assert.equal(shown.series[1].ys.length, 121);
};

