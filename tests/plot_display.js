'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

function canvas(parts, width = 300) {
    const tip = {};
    const scope = vm.createContext({
        $: () => tip, esc: String, placeTip: target => { target.hidden = false; },
        ResizeObserver: class { observe() {} },
        clearTimeout() {}, setTimeout() {},
    });
    for (const [file, text] of Object.entries(parts)) {
        if (/^terminal\/charts\/(plot|plots\/\w+)\.js$/.test(file))
            vm.runInContext(text, scope, {filename: file});
    }
    const events = new Map();
    const box = {clientWidth: width, clientHeight: 180, style: {}, scrollLeft: 0,
        getBoundingClientRect: () => ({left: 0}),
        addEventListener: (name, fn) => {
            assert.equal(events.has(name), false, name);
            events.set(name, fn);
        }};
    return {tip, box, events, draw: o => scope.plot(box, o)};
}

module.exports = async function plotDisplay(parts) {
    const {tip, box, events, draw} = canvas(parts);
    draw({xs: [], series: []});
    assert.match(box.innerHTML, /empty/);
    const data = {
        xs: [1, 2, 3, 4, 5, 6, 7],
        series: [
            {name: 'Column', type: 'bar', color: v => v > 0 ? 'lime' : 'red', ys: [1, 0, -3, 4, null, 2, 1]},
            {name: 'Line', color: 'blue', axis: 'r', dots: true, ys: [5, 6, null, 7, 9, 11, 12]},
        ],
        marks: [{x: 3.5, label: 'mark'}], zero: true, zoom: 'sample',
    };
    draw(data);
    const initial = box.innerHTML;
    assert.equal((initial.match(/<rect /g) || []).length, 5);
    assert.equal((initial.match(/<circle /g) || []).length, 6);
    assert.match(initial, />mark</);
    assert.doesNotMatch(initial, /NaN|Infinity/);
    const wheel = events.get('wheel');
    let handled = 0;
    const input = {clientX: 99, deltaX: 0, deltaY: -1, preventDefault() { handled++; }};
    wheel({...input, shiftKey: true});
    assert.equal(handled, 0);
    wheel(input);
    assert.equal(handled, 1);
    assert.ok(box._geo.W > box.clientWidth);
    assert.equal(box.style.cursor, 'grab');
    events.get('dblclick')();
    assert.equal(box.innerHTML, initial);
    events.get('mousemove')({clientX: 50});
    assert.match(tip.innerHTML, /Column/);
    assert.match(tip.innerHTML, /Line/);
    events.get('mouseleave')();
    assert.equal(tip.hidden, true);
    draw({...data, zoom: null, minStep: 100, focus: 6});
    assert.ok(box.scrollLeft > 0);
    assert.match(box.innerHTML, /position:sticky/);
    const noBars = {type: 'bar', ys: [null, undefined, NaN]};
    draw({xs: [1, 2, 3], series: [noBars]});
    assert.doesNotMatch(box.innerHTML, /<rect |NaN|Infinity/);
    draw({xs: [1, 2, 3], series: [{...noBars, axis: 'r'}, {ys: [2, 1, 3]}]});
    assert.match(box.innerHTML, /<path /);
    assert.doesNotMatch(box.innerHTML, /<rect |NaN|Infinity/);
};
module.exports.canvas = canvas;

