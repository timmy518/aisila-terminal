'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = async function optionPending(parts) {
    const requests = [];
    const scene = vm.createContext({
        fetch: url => new Promise((resolve, reject) => requests.push({
            url, fail: () => reject(new Error('test failure')),
            finish: symbol => resolve({ok: true, json: async () => ({symbol, expiries: []})}),
        })),
    });
    const name = 'terminal/options/request.js';
    vm.runInContext(parts[name], scene, {filename: name});
    const one = scene.loadOptions('ONE');
    const same = scene.loadOptions('ONE');
    const other = scene.loadOptions('TWO');
    assert.equal(requests.length, 2);
    assert.match(requests[0].url, /ONE/);
    assert.match(requests[1].url, /TWO/);
    requests[1].finish('TWO');
    assert.equal((await other).symbol, 'TWO');
    requests[0].fail();
    await Promise.all([assert.rejects(one, /test failure/), assert.rejects(same, /test failure/)]);
    const retry = scene.loadOptions('ONE');
    assert.equal(requests.length, 3);
    requests[2].finish('ONE');
    assert.equal((await retry).symbol, 'ONE');
    await scene.loadOptions('ONE');
    assert.equal(requests.length, 3);
};

