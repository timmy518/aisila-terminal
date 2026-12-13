// Exercise the lab picker with simulated requests, including delayed responses.
'use strict';
const assert = require('node:assert/strict');
const vm = require('node:vm');

module.exports = async function labCatalog(parts) {
    const ui = {};
    const requests = [];
    const render = [];
    const timers = new Map();
    let counter = 0;
    const ctx = vm.createContext({
        el: id => ui[id] || null, esc: text => String(text).replaceAll('<', '&lt;'),
        catCountry: '', catOpen: true, catalog: null, found: null, msg: '', FIN_ITEMS: [],
        getJSON(url) {
            return new Promise((resolve, reject) => requests.push({url, resolve, reject}));
        },
        setTimeout(fn) { timers.set(++counter, fn); return counter; },
        clearTimeout(id) { timers.delete(id); },
    });
    function node(id) {
        ui[id] = {id, value: '', innerHTML: '', style: {}, focus() {}, setSelectionRange() {}};
        return ui[id];
    }
    const box = node('lab-catbox');
    let builds = 0;
    Object.defineProperty(box, 'innerHTML', {
        set(html) {
            builds++;
            for (const match of html.matchAll(/id="(lab-[a-z-]+)"/g)) node(match[1]);
            ui['lab-cat'].innerHTML = html;
            render.push(html);
        },
    });
    const run = source => vm.runInContext(source, ctx, {timeout: 1500});
    for (const name of ['catalog_request', 'catalog_view', 'catalog']) run(parts['lab/' + name + '.js']);
    const data = {groups: [{country: 'KR', kind: 'sample', items: [{key: 'demo:x', name: 'example'}]}]};
    const first = run('loadCatalog()');
    assert.equal(requests[0].url, '/api/mkt/lab/catalog');
    requests.shift().resolve(data);
    await first;
    assert.ok(ui['lab-cat'].innerHTML.includes('example'));

    const click = dataset => ctx.onCatalogClick({target: {closest(selector) {
        const name = selector.slice(6, -1);
        return name in dataset ? {dataset} : null;
    }}});
    ctx.catalog = null;
    const failed = run('loadCatalog()');
    assert.match(ui['lab-cat'].innerHTML, /불러오는 중/);
    requests.shift().reject(new Error('offline'));
    await failed;
    assert.match(ui['lab-cat'].innerHTML, /다시 시도/);
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /불러오는 중|offline/);
    const retry = click({a: 'retry'});
    const duplicate = click({a: 'retry'});
    assert.equal(requests.length, 1);
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /다시 시도/);
    requests.shift().resolve({groups: [{}]});
    await Promise.all([retry, duplicate]);
    assert.match(ui['lab-cat'].innerHTML, /다시 시도/);
    const success = click({a: 'retry'});
    requests.shift().resolve(data);
    await success;
    assert.match(ui['lab-cat'].innerHTML, /example/);
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /다시 시도|불러오는 중/);

    assert.equal(builds, 1);
    const draft = {
        'lab-key': 'test:x', 'lab-find': 'KR', 'lab-paste': '2024,1\n2025,2',
        'lab-paste-name': 'example', 'lab-fin-sym': 'TEST', 'lab-fin-per': 'annual',
    };
    for (const [id, text] of Object.entries(draft)) ui[id].value = text;
    const restored = run('loadCatalog()');
    ctx.msg = 'sample <value>';
    requests.shift().resolve({groups: [{country: '<KR>', kind: 'test', items: []}]});
    await restored;
    assert.equal(builds, 1);
    for (const [id, text] of Object.entries(draft)) assert.equal(ui[id].value, text);
    assert.equal(ui['lab-cat-message'].textContent, ctx.msg);
    assert.ok(ui['lab-countries'].innerHTML.includes('&lt;KR'));
    assert.ok(!ui['lab-countries'].innerHTML.includes('<KR>'));
    ctx.msg = '';
    await click({country: ''});
    assert.equal(ui['lab-cat-message'].style.display, 'none');
    assert.equal(ui['lab-paste'].value, draft['lab-paste']);

    function enter(text) {
        ui['lab-find'].value = text;
        ctx.onCatalogInput({target: ui['lab-find']});
    }
    function fire() {
        assert.equal(timers.size, 1);
        const [id, fn] = timers.entries().next().value;
        timers.delete(id);
        return fn();
    }
    enter('first');
    const old = fire();
    const stale = requests.shift();
    enter('second');
    assert.match(ui['lab-cat'].innerHTML, /찾는 중/);
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /찾은 것이 없습니다/);
    const current = fire();
    const latest = requests.shift();
    assert.ok(latest.url.endsWith('q=second'));
    latest.resolve({rows: [{key: 'test:x', name: 'latest'}]});
    await current;
    stale.reject(new Error('old request failed'));
    await old;
    assert.match(ui['lab-cat'].innerHTML, /latest/);
    const nested = click({set: 'id/1'});
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /찾은 것이 없습니다/);
    const pending = requests.shift();
    assert.ok(pending.url.endsWith('id%2F1'));
    await click({a: 'back'});
    pending.resolve({rows: [{key: 'test:y', name: 'obsolete'}]});
    await nested;
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /obsolete/);
    enter('gone');
    enter('');
    assert.equal(timers.size, 0);
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /찾는 중/);
    enter('changed');
    const changed = fire();
    await click({country: 'KR'});
    requests.shift().resolve({rows: [{key: 'test:z', name: 'ignored'}]});
    await changed;
    assert.doesNotMatch(ui['lab-cat'].innerHTML, /ignored/);
    assert.equal(ui['lab-paste'].value, draft['lab-paste']);
};
