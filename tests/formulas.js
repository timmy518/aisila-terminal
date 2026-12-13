'use strict';
const assert = require('node:assert/strict');

module.exports = function checkFormulas(formula) {
    const funcs = formula.FUNCS;
    assert.equal(new Set(funcs.map(f => f.id)).size, funcs.length);
    for (const entry of funcs) {
        assert.equal(formula.BY_NAME.get(entry.id), entry);
        assert.equal(formula.BY_NAME.get(entry.ko), entry);
    }
    const sample = {
        t: Array.from({length: 45}, (_, i) => 19660 + i),
        v: Array.from({length: 45}, (_, i) => 10 + i),
        freq: 'D',
    };
    const env = {vars: new Map([['prices', sample]])};
    const run = text => formula.run(text, env);
    assert.equal(run('diff(prices,2)').v.at(-1), 2);
    assert.equal(run('차분(prices,2)').v.at(-1), 2);
    assert.equal(run('rsi(prices,14)').v.at(-1), 100);
    assert.ok(Math.abs(run('slope(prices)') - 1) < 1e-8);
    assert.equal(run('variance(prices)'), 172.5);
    assert.equal(run('분산(prices)'), run('variance(prices)'));
    assert.equal(run('var(prices)'), run('VaR(prices)'));
    assert.notEqual(run('var(prices)'), run('variance(prices)'));
    const macd = run('macd(prices)').v.at(-1);
    const signal = run('macdsig(prices)').v.at(-1);
    assert.ok(Math.abs(macd - signal - run('macdhist(prices)').v.at(-1)) < 1e-8);
    assert.ok(run('bbu(prices)').v.at(-1) > run('bbl(prices)').v.at(-1));
    const nested = {fns: new Map(), vars: env.vars};
    nested.fns.set('loop', {name: 'loop', params: ['a'], ast: formula.parse('loop(a)')});
    assert.throws(() => formula.run('loop(prices)', nested), /자기 자신/);
};

