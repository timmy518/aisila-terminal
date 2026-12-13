'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = async function labViews(parts) {
    const data = {
        A: {t: [1, 2, 3, 4, 5, 6], v: [11, 14, 15, 18, 22, 24]},
        B: {t: [1, 3, 4, 5, 6, 7], v: [8, 2, 7, 3, 12, 9]},
    };
    const ws = {items: ['A', 'B'].map(key => ({var: key, name: key, color: 'gray'}))};
    const ctx = vm.createContext({ws, esc: String, valueOf: item => data[item.var],
        tableHtml: rows => JSON.stringify(rows)});
    const entry = parts['lab_formula/entry.js'].replace(
        /\/\* @include ([a-z0-9_./]+) \*\/(?:\r?\n|$)/g, (_, name) => parts[name]);
    vm.runInContext(entry, ctx);
    ctx.F = ctx.LabFormula;
    for (const [file, source] of Object.entries(parts)) {
        if (/^lab\/(views|views\/\w+)\.js$/.test(file))
            vm.runInContext(source, ctx, {filename: file});
    }
    const show = (kind, extra) => {
        ws.view = {kind, x: 'A', y: 'B', ...extra};
        return ctx.viewBuild();
    };
    const dots = show('scatter').spec.panes[0].series;
    assert.deepEqual(Array.from(dots[0].y), [8, 8, 2, 7, 3, 12]);
    assert.equal(dots[1].type, 'line');
    const hist = show('hist', {bins: 2}).spec.panes[0].series[0];
    assert.equal(hist.y.length, 5);
    assert.equal(hist.y.reduce((a, b) => a + b), 6);
    const curve = show('curve', {curve: 'B=10,A=0.25'}).spec.panes[0].series[0];
    assert.deepEqual(Array.from(curve.x), [0.25, 10]);
    assert.deepEqual(Array.from(curve.y), [24, 9]);
    const heat = show('corr', {vars: 'A,B', what: 'ret'});
    assert.equal(heat.spec, null);
    assert.match(heat.html, /1\.00/);
    assert.equal(show('scatter', {y: 'Missing'}).spec.panes.length, 0);
    assert.equal(show('hist', {x: 'Missing'}).spec.panes.length, 0);
};

