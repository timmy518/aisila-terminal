'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = async function optionSequence(parts) {
    const pending = [];
    const views = [];
    const scene = vm.createContext({
        store: {get: (_, fallback) => fallback, set() {}},
        console: {warn() {}},
        loadOptions: symbol => new Promise((resolve, reject) => pending.push({
            symbol, fail: () => reject(new Error('unavailable')),
            finish: index => resolve({sym: symbol, expiries: [{}], index}),
        })),
        render: (...snapshot) => views.push(snapshot),
    });
    for (const key of ['state', 'controller']) {
        const name = 'terminal/options/' + key + '.js';
        vm.runInContext(parts[name], scene, {filename: name});
    }
    vm.runInContext('opRender = () => render(opSym, opData && opData.index, opErr);', scene);
    const first = scene.opLoad('ONE');
    const second = scene.opLoad('TWO');
    pending[1].finish(2);
    await second;
    const count = views.length;
    pending[0].fail();
    await first;
    assert.deepEqual(views.at(-1), ['TWO', 2, '']);
    assert.equal(views.length, count);
    const early = scene.opLoad('ONE');
    const middle = scene.opLoad('TWO');
    const last = scene.opLoad('ONE');
    pending[4].finish(5);
    await last;
    pending[3].fail();
    pending[2].finish(3);
    await Promise.all([early, middle]);
    assert.deepEqual(views.at(-1), ['ONE', 5, '']);
    const failed = scene.opLoad('OFF');
    pending[5].fail();
    await failed;
    assert.deepEqual(views.at(-1).slice(0, 2), ['OFF', null]);
    assert.match(views.at(-1)[2], /unavailable/);
};

