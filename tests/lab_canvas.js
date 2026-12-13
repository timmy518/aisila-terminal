'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

function prepare(parts, dpr = 2, width = 640, height = 360) {
    const ops = [], event = {};
    const brush = {measureText: text => ({width: String(text).length * 7})};
    for (const k of ['setTransform', 'clearRect', 'fillRect', 'strokeRect', 'beginPath',
            'moveTo', 'lineTo', 'fill', 'fillText', 'stroke', 'save', 'restore', 'rect',
            'clip', 'closePath', 'arc', 'setLineDash']) {
        brush[k] = (...args) => ops.push([k, ...args]);
    }
    const canvas = {
        style: {}, addEventListener: (key, fn) => { event[key] = fn; },
        getContext: () => brush, getBoundingClientRect: () => ({left: 0, top: 0}),
    };
    const env = vm.createContext({
        window: {devicePixelRatio: dpr}, document: {createElement: () => canvas},
        ResizeObserver: class { observe() {} },
        getComputedStyle: () => ({getPropertyValue: () => ''}),
    });
    const entry = parts['lab_chart/entry.js'].replace(
        /\/\* @include ([a-z0-9_./]+) \*\/(?:\r?\n|$)/g, (_, name) => parts[name]);
    vm.runInContext(entry, env, {filename: 'lab_chart.js'});
    const chart = new env.window.LabChart({
        style: {}, clientWidth: width, clientHeight: height, appendChild() {},
    });
    return {chart, ops, event, canvas};
}

module.exports = async function labCanvas(parts) {
    const {chart, ops, event, canvas} = prepare(parts);
    chart.draw();
    assert.equal(canvas.width, 1280);
    assert.ok(ops.some(r => r[0] === 'fillText'));
    const x = Array.from({length: 40}, (_, i) => 19800 + i);
    const line = (type, axis) => ({x, type, axis, color: 'blue', name: type,
        y: x.map((_, i) => 11 + i), o: x.map(() => 14), h: x.map(() => 55), l: x.map(() => 5)});
    chart.set({xMode: 'date', panes: [
        {log: {r: true}, series: [line('line', 'l'), line('area', 'r'), line('dots', 'l2')]},
        {series: [line('bar', 'l'), line('candle', 'r'), line('step', 'r2')]},
    ], marks: [{x: x[3], label: 'sample'}]});
    assert.equal(chart.rects.length, 2);
    for (const kind of ['arc', 'stroke', 'fillRect', 'fill', 'clip'])
        assert.ok(ops.some(row => row[0] === kind), kind);
    assert.ok(ops.some(row => row[0] === 'fillText' && row[1] === 'sample'));
    assert.equal(ops.filter(row => row[0] === 'save').length, ops.filter(row => row[0] === 'restore').length);
    const span = () => chart.view[1] - chart.view[0];
    const initial = span();
    event.wheel({deltaY: -1, clientX: 315, preventDefault() {}});
    assert.ok(span() < initial);
    event.mousemove({clientX: 335, clientY: 45, buttons: 0});
    assert.ok(chart.hoverInfo());
    event.dblclick();
    assert.equal(span(), initial);
    event.mouseleave();
    assert.equal(chart.hover, null);
    const missingLog = {x: [1, 2], y: [-1, 0], name: 'bar', color: 'gray', type: 'bar'};
    const mixedLog = {
        type: 'candle', name: 'candle', x: [1, 2], y: [1, 3],
        h: [2, 4], l: [-1, 2], o: [0, 2], color: 'blue',
    };
    chart.set({xMode: 'number', panes: [{log: {l: true}, series: [missingLog]}]});
    chart.set({xMode: 'number', panes: [{log: {l: true}, series: [mixedLog]}]});
    for (const row of ops) {
        for (const n of row) if (typeof n === 'number') assert.ok(Number.isFinite(n), row[0]);
    }
};
module.exports.prepare = prepare;

