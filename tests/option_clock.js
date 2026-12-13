'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = async function optionClock(parts) {
    let now;
    class Clock extends Date {
        static now() { return now; }
    }
    let requests = 0;
    let day;
    const scene = vm.createContext({
        Date: Clock,
        fetch: async () => {
            requests++;
            const body = {expiries: [{date: day, calls: [[105], [95]], puts: [[100], [95]]}]};
            return {ok: true, json: async () => body};
        },
    });
    for (const key of ['layout/clock', 'calendar/time', 'options/request']) {
        const name = 'terminal/' + key + '.js';
        vm.runInContext(parts[name], scene, {filename: name});
    }
    for (const [date, utcHour] of [
        ['2026-01-16', 21], ['2026-03-06', 21], ['2026-03-09', 20],
        ['2026-07-17', 20], ['2026-10-30', 20], ['2026-11-02', 21],
    ]) {
        day = date;
        now = Date.parse(day + 'T' + (utcHour - 1) + ':30:00Z');
        const symbol = 'FIXTURE' + day;
        const original = await scene.loadOptions(symbol);
        const item = original.expiries[0];
        assert.equal(Math.round(item.dte * 1440), 30, day);
        assert.deepEqual(Array.from(item.strikes), [95, 100, 105]);
        assert.equal(item.call.get(95)[0], 95);
        assert.equal(item.put.get(100)[0], 100);
        now += 45000;
        const cached = await scene.loadOptions(symbol);
        assert.equal(cached, original);
        assert.equal(Math.round(cached.expiries[0].dte * 86400), 1755);
        now += 1800000;
        assert.equal((await scene.loadOptions(symbol)).expiries[0].dte, 0);
    }
    assert.equal(requests, 12);
};

